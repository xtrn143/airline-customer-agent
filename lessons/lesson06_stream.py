from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import interrupt, Command
from pydantic import BaseModel


class ValidateResult(BaseModel):
    code: str | None = None
    level: str | None = None
    message: str | None = None
    alternative: list[str] | None = None


class State(BaseModel):
    user_input: str | None = None
    pnr: str | None = None
    parsed_intent: str | None = None
    validate_result: ValidateResult | None = None


def llm_extract_node(state: State):
    print("\n[节点执行] llm_extract_node")
    text = state.user_input
    if "改签" in text and "PNR" in text:
        return {
            "pnr": "ABC123",
            "parsed_intent": "change_flight"
        }
    else:
        return {
            "pnr": None,
            "parsed_intent": "unknown"
        }


def validate_node(state: State):
    print("\n[节点执行] validate_node")
    pnr = state.pnr
    if pnr == "ABC123":
        res = ValidateResult(
            code="INFANT_FULL",
            level="block",
            message="该航班婴儿配额已满，请选择备选航班",
            alternative=["CA4567", "CA4568"]
        )
    else:
        res = ValidateResult(
            code="OK",
            level="pass",
            message="校验通过，可以改签"
        )
    return {"validate_result": res}


def route_validate(state: State):
    vr = state.validate_result
    if vr.level == "block":
        return "ask_reselect"
    else:
        return "pass_flow"


def ask_reselect_node(state: State):
    print("\n[节点执行] ask_reselect_node，准备中断等待选择")
    vr = state.validate_result
    prompt = f"{vr.message}，可选：{','.join(vr.alternative)}"
    selected = interrupt(prompt)
    return {"pnr": selected}


def pass_flow_node(state: State):
    print(f"\n✅ {state.validate_result.message}，PNR：{state.pnr}")
    return {}


builder = StateGraph(State)
builder.add_node("llm_extract", llm_extract_node)
builder.add_node("validate", validate_node)
builder.add_node("ask_reselect", ask_reselect_node)
builder.add_node("pass_flow", pass_flow_node)

builder.add_edge(START, "llm_extract")
builder.add_edge("llm_extract", "validate")
builder.add_conditional_edges("validate", route_validate)
builder.add_edge("ask_reselect", "validate")
builder.add_edge("pass_flow", END)

checkpointer = MemorySaver()
graph = builder.compile(checkpointer=checkpointer)


if __name__ == "__main__":
    thread_config = {"configurable": {"thread_id": "user-001"}}

    print("==== 第一轮启动 ====")
    for chunk in graph.stream({"user_input": "我要改签，PNR 是 ABC123"}, thread_config):
        print("--- chunk：", chunk)

    print("\n==== 提交选择 CA4567，恢复执行 ====")
    for chunk in graph.stream(Command(resume="CA4567"), thread_config):
        print("--- chunk：", chunk)
