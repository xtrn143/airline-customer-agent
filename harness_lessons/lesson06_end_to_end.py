from pathlib import Path
from typing import Literal
from pydantic import BaseModel, Field, ValidationError
from deepseek_harness import DeepSeekHarness
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
import re

# ========== 1. 结构化抽取模型（沿用 lesson04） ==========
class PassengerIntent(BaseModel):
    intent: Literal["改签", "退票", "行李咨询", "航班查询", "其他"]
    pnr: str | None = Field(description="PNR，未提及为 None")
    has_infant: bool
    raw_note: str | None


def clean_json_text(text: str) -> str:
    match = re.search(r"```json\s*([\s\S]*?)\s*```", text)
    if match:
        return match.group(1).strip()
    return text.strip()


def extract_passenger_intent(harness, session_id: str, user_input: str, max_retry=2):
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
        if error_msg:
            p = prompt + f"\n上次校验出错：{error_msg}，请修正输出合法JSON。"
        else:
            p = prompt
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


# ========== 2. LangGraph 的 State 定义 ==========
class AgentState(BaseModel):
    user_text: str
    intent_info: PassengerIntent | None = None
    msg_to_user: str | None = None


# ========== 3. LangGraph 节点定义 ==========
def llm_extract_node(state: AgentState):
    """节点：调用 Harness 做意图抽取"""
    sid = "flow-extract-001"
    info = extract_passenger_intent(harness, sid, state.user_text)
    if info:
        return {"intent_info": info}
    else:
        return {"msg_to_user": "识别失败，将为您转接人工客服。"}


def check_change_fee_rule_node(state: AgentState):
    """节点：改签业务校验（模拟业务插件）"""
    info = state.intent_info
    if info.pnr and info.pnr.startswith("V"):
        return {"msg_to_user": "您好，您这个特价票不支持自愿改签。"}
    return {"msg_to_user": "您好，您的客票支持改签，接下来为您确认改签航班。"}


def default_reply_node(state: AgentState):
    """非改签意图的通用回复"""
    info = state.intent_info
    if info.intent == "退票":
        return {"msg_to_user": "已识别您需要退票，请提供PNR。"}
    elif info.intent == "行李咨询":
        return {"msg_to_user": "行李咨询：经济舱免费托运行李额度20kg。"}
    else:
        return {"msg_to_user": "已收到您的诉求。"}


# 分支路由函数：根据抽取出来的 intent 走向不同节点
def route_by_intent(state: AgentState):
    if state.msg_to_user:
        return "end"
    intent = state.intent_info.intent
    if intent == "改签":
        return "change_ticket_check"
    else:
        return "default_reply"


# ========== 4. 主流程构建 ==========
def build_graph():
    builder = StateGraph(AgentState)
    builder.add_node("extract", llm_extract_node)
    builder.add_node("change_ticket_check", check_change_fee_rule_node)
    builder.add_node("default_reply", default_reply_node)

    builder.add_edge(START, "extract")
    builder.add_conditional_edges("extract", route_by_intent, {
        "change_ticket_check": "change_ticket_check",
        "default_reply": "default_reply",
        "end": END
    })
    builder.add_edge("change_ticket_check", END)
    builder.add_edge("default_reply", END)

    graph = builder.compile(checkpointer=MemorySaver())
    return graph


# ========== 入口 ==========
if __name__ == "__main__":
    dsh_home = Path("./.dsh_home_lesson06").resolve()
    workspace = Path("./workspace_lesson06").resolve()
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

    graph = build_graph()
    thread_config = {"configurable": {"thread_id": "thread-001"}}

    # 测试输入，可以换成别的句子测试分支
    user_input = "我想要改签，PNR V12345，带婴儿"
    result = graph.invoke({"user_text": user_input}, thread_config)
    print("客服回复：", result["msg_to_user"])
