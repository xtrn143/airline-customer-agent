from typing import Annotated, TypedDict
import operator


class State(TypedDict):
    pnr: str | None
    # 收集多条校验结果到列表，用 operator.add 追加
    check_items: Annotated[list, operator.add]


def check_bag_node(state: State):
    print("[并行] 行李校验")
    ok = state["pnr"].startswith("ABC")
    item = {"type": "bag", "ok": ok, "msg": "行李额度校验通过" if ok else "行李超重"}
    # 返回【列表】，适配 add 追加 reducer
    return {"check_items": [item]}


def check_time_node(state: State):
    print("[并行] 时间校验")
    ok = state["pnr"].startswith("ABC")
    item = {"type": "time", "ok": ok, "msg": "起飞间隔符合规则" if ok else "距离起飞时间不足"}
    return {"check_items": [item]}


def aggregate_node(state: State):
    print("\n[汇总] 全部校验结果：")
    for it in state["check_items"]:
        print(it)

    all_ok = all(it["ok"] for it in state["check_items"])
    if all_ok:
        print("✅ 全部校验通过")
    else:
        print("❌ 存在校验不通过项")
    return {}


from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver

builder = StateGraph(State)
builder.add_node("check_bag", check_bag_node)
builder.add_node("check_time", check_time_node)
builder.add_node("aggregate", aggregate_node)

builder.add_edge(START, "check_bag")
builder.add_edge(START, "check_time")
builder.add_edge("check_bag", "aggregate")
builder.add_edge("check_time", "aggregate")
builder.add_edge("aggregate", END)

graph = builder.compile(checkpointer=MemorySaver())


if __name__ == "__main__":
    config = {"configurable": {"thread_id": "reducer-001"}}
    print("==== 并行校验 + 标准追加 reducer ====")
    for chunk in graph.stream({"pnr": "ABC123"}, config, stream_mode="updates"):
        print("chunk:", chunk)
    for chunk in graph.stream({"pnr": "CDE123"}, config, stream_mode="updates"):
            print("chunk:", chunk)
