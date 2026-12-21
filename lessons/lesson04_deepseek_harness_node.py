from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from pydantic import BaseModel


class ExtractResult(BaseModel):
    """期望大模型输出的结构化结果"""
    intent: str | None = None
    pnr: str | None = None
    reason: str | None = None


class State(BaseModel):
    user_input: str | None = None
    llm_raw_reply: str | None = None
    parsed: ExtractResult | None = None


def llm_parse_node(state: State):
    """LLM 节点：接收用户一句话，提取意图 + PNR"""
    user_text = state.user_input

    # ========== 这里是模拟大模型返回，正式环境替换成真实调用 ==========
    # 示例：用户说 "我想改签，PNR 是 ABC123"
    if "改签" in user_text and "ABC123" in user_text:
        parsed = ExtractResult(
            intent="change_flight",
            pnr="ABC123",
            reason="用户明确提出改签并且提供了 PNR"
        )
    else:
        parsed = ExtractResult(
            intent="unknown",
            pnr=None,
            reason="无法识别用户请求，请重新提问"
        )
    # ================================================================

    return {
        "parsed": parsed,
        "llm_raw_reply": f"模型识别完成，intent={parsed.intent}, pnr={parsed.pnr}"
    }


def route_intent(state: State):
    """路由：根据 LLM 识别结果分流"""
    p = state.parsed
    if p.intent == "change_flight" and p.pnr is not None:
        return "continue_flow"
    else:
        return "ask_reinput"


def continue_flow_node(state: State):
    print(f"【流程分支】识别成功，PNR：{state.parsed.pnr}，进入改签校验")
    return {}


def ask_reinput_node(state: State):
    print(f"【提示分支】{state.parsed.reason}")
    return {}


builder = StateGraph(State)
builder.add_node("llm_parse", llm_parse_node)
builder.add_node("continue_flow", continue_flow_node)
builder.add_node("ask_reinput", ask_reinput_node)

builder.add_edge(START, "llm_parse")
builder.add_conditional_edges("llm_parse", route_intent)
builder.add_edge("continue_flow", END)
builder.add_edge("ask_reinput", END)

checkpointer = MemorySaver()
graph = builder.compile(checkpointer=checkpointer)


if __name__ == "__main__":
    thread_config = {"configurable": {"thread_id": "user-001"}}

    print("=== 测试 1：用户输入：我想改签，PNR 是 ABC123 ===")
    res1 = graph.invoke({"user_input": "我想改签，PNR 是 ABC123"}, thread_config)
    print(res1, "\n")

    print("=== 测试 2：用户输入：帮我查一下航班 ===")
    res2 = graph.invoke({"user_input": "帮我查一下航班"}, thread_config)
    print(res2)
