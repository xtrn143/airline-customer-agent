from pathlib import Path
from typing import TypedDict, Literal
from langgraph.graph import StateGraph, START, END
from deepseek_harness import DeepSeekHarness

# ========== State 定义 ==========
class AgentState(TypedDict):
    user_text: str
    intent: str | None
    intent_raw: str | None
    reply: str | None

# ========== 配置 ==========
DSH_HOME = Path("./.dsh_xing_demo").resolve()
PROFILE = "sdk-minimal"
XING_PROVIDER = "xing-intent"
XING_MODEL = "Xing4.0-29B-Intent"

# 意图映射，和之前保持一致
INTENT_MAP = {
    "change_ticket": "change_ticket_check",
    "inquiry": "default_reply",
    "end": END
}

# ========== 节点：用 Harness 调用 Xing 做意图识别 ==========
def intent_recognize_node(state: AgentState):
    user_text = state["user_text"]
    prompt = f"""
你是意图分类模型，只输出 JSON。
可选意图：change_ticket（改签）、inquiry（普通咨询）、end（结束对话）
用户输入：{user_text}
输出格式：{{"intent": "xxx"}}
"""
    with DeepSeekHarness(
        provider=XING_PROVIDER,
        model=XING_MODEL,
        dsh_home=str(DSH_HOME),
        profile=PROFILE,
    ) as harness:
        run_result = harness.run(prompt, session_id="xing-harness-session-001")

    raw_text = run_result.final_response
    intent = None
    try:
        import json
        parsed = json.loads(raw_text)
        intent = parsed.get("intent")
    except Exception:
        intent = "inquiry"

    return {
        "intent_raw": raw_text,
        "intent": intent
    }

# ========== 业务节点 ==========
def change_ticket_check(state: AgentState):
    return {"reply": "收到改签请求，请提供 PNR 编号和新的航班日期。"}

def default_reply(state: AgentState):
    return {"reply": "客服收到，请问还有什么可以帮您？"}

# ========== 路由函数 ==========
def route_intent(state: AgentState) -> Literal["change_ticket_check", "default_reply", END]:
    intent = state.get("intent")
    if intent == "change_ticket":
        return "change_ticket_check"
    elif intent == "inquiry":
        return "default_reply"
    return END

# ========== 构建图 ==========
builder = StateGraph(AgentState)
builder.add_node("intent_recognize", intent_recognize_node)
builder.add_node("change_ticket_check", change_ticket_check)
builder.add_node("default_reply", default_reply)

builder.add_edge(START, "intent_recognize")
builder.add_conditional_edges(
    "intent_recognize",
    route_intent
)
builder.add_edge("change_ticket_check", END)
builder.add_edge("default_reply", END)

graph = builder.compile()

# ========== 运行测试 ==========
if __name__ == "__main__":
    test_inputs = [
        "我想要改签机票",
        "请问行李规定是什么",
        "没有别的问题了"
    ]
    for text in test_inputs:
        print(f"\n==== 用户输入：{text} ====")
        res = graph.invoke({"user_text": text})
        print(f"识别 raw：{res.get('intent_raw')}")
        print(f"识别意图：{res.get('intent')}")
        print(f"输出回复：{res.get('reply')}")
