import os
import json
import re
from pathlib import Path
from typing import Literal
from openai import OpenAI
from pydantic import BaseModel, Field, ValidationError
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from deepseek_harness import DeepSeekHarness

# ========== 1. 统一数据契约 ==========
class PassengerIntent(BaseModel):
    intent: Literal["改签", "退票", "行李咨询", "航班查询", "其他"]
    pnr: str | None = Field(description="PNR")
    has_infant: bool
    raw_note: str | None


class AgentState(BaseModel):
    user_text: str
    intent_info: PassengerIntent | None = None
    msg_to_user: str | None = None
    extract_source: str | None = None


# ========== 2. Harness 抽取（降级兜底，来自 lesson04） ==========
def clean_json_text(text: str) -> str:
    match = re.search(r"```json\s*([\s\S]*?)\s*```", text)
    if match:
        return match.group(1).strip()
    return text.strip()


def extract_passenger_intent_harness(harness, session_id: str, user_input: str, max_retry=2):
    prompt = """
你是航空客服意图抽取器。
严格只输出 JSON，不要额外文字。
可选intent：改签 / 退票 / 行李咨询 / 航班查询 / 其他。
schema：
{
  "intent": "字符串",
  "pnr": "字符串或者null",
  "has_infant": true/false,
  "raw_note": "字符串或者null"
}
用户原话：
""" + user_input
    error_msg = ""
    for _ in range(max_retry + 1):
        p = prompt
        if error_msg:
            p += f"\n上次校验出错：{error_msg}，请修正输出合法JSON。"
        res = harness.run(p, session_id=session_id)
        raw = res.final_response
        if not raw:
            error_msg = "返回为空"
            continue
        try:
            json_str = clean_json_text(raw)
            return PassengerIntent.model_validate_json(json_str)
        except ValidationError as e:
            error_msg = str(e)
    return None


# ========== 3. Xing 调用封装 ==========
def call_xing_intent(user_text: str):
    api_key = os.getenv("TELEAI_API_KEY")
    if not api_key:
        print("警告：未配置 TELEAI_API_KEY，Xing 调用跳过")
        return None

    client = OpenAI(
        base_url="https://api-maas.teleai.com.cn/v1",
        api_key=api_key
    )
    intent_def = [
        {
            "category": "改签",
            "description": "旅客想要变更已购机票的航班",
            "args": [
                {"name": "pnr", "description": "客票PNR编号"},
                {"name": "has_infant", "description": "是否携带婴儿"},
                {"name": "raw_note", "description": "旅客补充说明"}
            ]
        },
        {
            "category": "退票",
            "description": "旅客申请机票退票",
            "args": [
                {"name": "pnr", "description": "客票PNR编号"},
                {"name": "has_infant", "description": "是否携带婴儿"},
                {"name": "raw_note", "description": "旅客补充说明"}
            ]
        },
        {
            "category": "行李咨询",
            "description": "咨询行李额度、行李规则",
            "args": [{"name": "raw_note", "description": "旅客补充说明"}]
        },
        {
            "category": "航班查询",
            "description": "查询航班时刻、航班状态",
            "args": [{"name": "raw_note", "description": "旅客补充说明"}]
        },
        {
            "category": "其他",
            "description": "不属于上面分类的诉求",
            "args": [{"name": "raw_note", "description": "旅客补充说明"}]
        }
    ]
    prompt_content = f"""
### 任务说明
你是航空客服语义解析器，根据下面定义的候选类别和参数，解析用户输入，输出标准 JSON。
### 候选类别定义
{json.dumps(intent_def, ensure_ascii=False)}
### 输入内容
{user_text}
"""
    try:
        resp = client.chat.completions.create(
            model="Xing4.0-29B-Intent",
            messages=[{"role": "user", "content": prompt_content}],
            temperature=0,
            max_completion_tokens=512,
            extra_body={"chat_template_kwargs": {"enable_thinking": False}}
        )
        content = resp.choices[0].message.content.strip()
        return json.loads(content)
    except Exception as e:
        print(f"Xing 调用异常：{e}")
        return None


def map_xing_result_to_passenger_intent(xing_out) -> PassengerIntent | None:
    """修复：args 是 list，元素是 {name,value}"""
    if not xing_out or not isinstance(xing_out, list) or len(xing_out) == 0:
        return None
    item = xing_out[0]
    cat = item.get("category")
    arg_list = item.get("args", [])

    arg_dict = {}
    for slot in arg_list:
        n = slot.get("name")
        v = slot.get("value")
        if n:
            arg_dict[n] = v

    pnr = arg_dict.get("pnr")
    raw_note = arg_dict.get("raw_note")
    has_infant_raw = arg_dict.get("has_infant", "false")
    has_infant = str(has_infant_raw).lower() == "true"

    try:
        return PassengerIntent(
            intent=cat,
            pnr=pnr,
            has_infant=has_infant,
            raw_note=raw_note
        )
    except ValidationError:
        return None


# ========== 4. LangGraph 节点 ==========
def xing_extract_node(state: AgentState, harness):
    user_text = state.user_text
    xing_raw = call_xing_intent(user_text)
    intent_obj = map_xing_result_to_passenger_intent(xing_raw)

    if intent_obj:
        return {
            "intent_info": intent_obj,
            "extract_source": "xing"
        }
    else:
        fallback_res = extract_passenger_intent_harness(harness, "fallback-sid", user_text)
        if fallback_res:
            return {
                "intent_info": fallback_res,
                "extract_source": "harness_fallback"
            }
        else:
            return {
                "msg_to_user": "识别失败，将为您转接人工客服。"
            }


def check_change_fee_rule_node(state: AgentState):
    info = state.intent_info
    if info.pnr and info.pnr.startswith("V"):
        return {"msg_to_user": "您好，您这个特价票不支持自愿改签。"}
    return {"msg_to_user": "您好，您的客票支持改签，接下来为您确认改签航班。"}


def default_reply_node(state: AgentState):
    info = state.intent_info
    if info.intent == "退票":
        return {"msg_to_user": "已识别您需要退票，请提供PNR。"}
    elif info.intent == "行李咨询":
        return {"msg_to_user": "行李咨询：经济舱免费托运行李额度20kg。"}
    else:
        return {"msg_to_user": "已收到您的诉求。"}


def route_by_intent(state: AgentState):
    if state.msg_to_user:
        return "end"
    intent = state.intent_info.intent
    if intent == "改签":
        return "change_ticket_check"
    else:
        return "default_reply"


def build_graph(harness):
    builder = StateGraph(AgentState)
    builder.add_node("xing_extract", lambda s: xing_extract_node(s, harness))
    builder.add_node("change_ticket_check", check_change_fee_rule_node)
    builder.add_node("default_reply", default_reply_node)

    builder.add_edge(START, "xing_extract")
    builder.add_conditional_edges(
        "xing_extract",
        route_by_intent,
        {
            "change_ticket_check": "change_ticket_check",
            "default_reply": "default_reply",
            "end": END
        }
    )
    builder.add_edge("change_ticket_check", END)
    builder.add_edge("default_reply", END)
    return builder.compile(checkpointer=MemorySaver())


if __name__ == "__main__":
    dsh_home = Path("./.dsh_xing_demo").resolve()
    workspace = Path("./workspace_xing_demo").resolve()
    dsh_home.mkdir(parents=True, exist_ok=True)
    workspace.mkdir(parents=True, exist_ok=True)

    harness = DeepSeekHarness(
        provider="deepseek-official",
        model="deepseek-v4-flash",
        profile="sdk-minimal",
        max_tokens=8192,
        dsh_home=str(dsh_home),
        cwd=str(workspace),
    )

    graph = build_graph(harness)
    thread_config = {"configurable": {"thread_id": "xing-thread-001"}}

    user_input = "我想要改签，PNR 是 ABC789，带婴儿"
    result = graph.invoke({"user_text": user_input}, thread_config)

    print("抽取来源：", result.get("extract_source"))
    print("客服回复：", result["msg_to_user"])
