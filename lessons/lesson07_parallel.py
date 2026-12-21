from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from pydantic import BaseModel


class BagResult(BaseModel):
    ok: bool | None = None
    msg: str | None = None


class TimeResult(BaseModel):
    ok: bool | None = None
    msg: str | None = None


class State(BaseModel):
    pnr: str | None = None
    bag_result: BagResult | None = None
    time_result: TimeResult | None = None


def check_bag_node(state: State):
    print("[并行] 开始行李校验")
    ok = state.pnr.startswith("ABC")
    return {
        "bag_result": BagResult(
            ok=ok,
            msg="行李额度校验通过" if ok else "行李超重"
        )
    }


def check_time_node(state: State):
    print("[并行] 开始时间校验")
    ok = state.pnr.startswith("ABC")
    return {
        "time_result": TimeResult(
            ok=ok,
            msg="起飞间隔符合规则" if ok else "距离起飞时间不足"
        )
    }


def aggregate_node(state: State):
    print("\n[汇总节点] 收集并行校验结果")
    bag_ok = state.bag_result.ok
    time_ok = state.time_result.ok
    if bag_ok and time_ok:
        print("✅ 全部校验通过，可以改签")
    else:
        print("❌ 校验不通过")
    return {}


builder = StateGraph(State)
builder.add_node("check_bag", check_bag_node)
builder.add_node("check_time", check_time_node)
builder.add_node("aggregate", aggregate_node)

builder.add_edge(START, "check_bag")
builder.add_edge(START, "check_time")

builder.add_edge("check_bag", "aggregate")
builder.add_edge("check_time", "aggregate")
builder.add_edge("aggregate", END)

checkpointer = MemorySaver()
graph = builder.compile(checkpointer=checkpointer)


if __name__ == "__main__":
    config = {"configurable": {"thread_id": "p-001"}}
    print("==== 并行校验，PNR=ABC123 ====")
    for chunk in graph.stream({"pnr": "ABC123"}, config, stream_mode="updates"):
        print("chunk:", chunk)
