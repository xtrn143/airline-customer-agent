from typing import TypedDict, Annotated
import operator
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Send


class State(TypedDict):
    pnr: str | None
    check_tasks: list[str]
    results: Annotated[list, operator.add]


def prepare_tasks_node(state: State):
    """节点只负责把任务列表放到 state，不返回 Send"""
    return {}


def dynamic_fanout_router(state: State):
    """条件边路由函数返回 Send 列表，这才是官方位置"""
    sends = []
    for task_name in state["check_tasks"]:
        sends.append(Send("single_check_node", {"pnr": state["pnr"], "task": task_name}))
    return sends


def single_check_node(state: dict):
    task = state["task"]
    pnr = state["pnr"]
    ok = pnr.startswith("ABC")
    msg = f"{task} 校验成功" if ok else f"{task} 校验失败"
    return {"results": [{"task": task, "ok": ok, "msg": msg}]}


def collect_result_node(state: State):
    print("\n=== 收集全部动态并行结果 ===")
    for item in state["results"]:
        print(item)
    all_ok = all(i["ok"] for i in state["results"])
    if all_ok:
        print("✅ 全部校验通过")
    else:
        print("❌ 存在校验失败项")
    return {}


builder = StateGraph(State)
builder.add_node("prepare_tasks", prepare_tasks_node)
builder.add_node("single_check_node", single_check_node)
builder.add_node("collect_result", collect_result_node)

builder.add_edge(START, "prepare_tasks")
# 重点：条件边接收路由函数，由它输出 Send
builder.add_conditional_edges("prepare_tasks", dynamic_fanout_router)
builder.add_edge("single_check_node", "collect_result")
builder.add_edge("collect_result", END)

graph = builder.compile(checkpointer=MemorySaver())


if __name__ == "__main__":
    cfg = {"configurable": {"thread_id": "send-001"}}
    input_state = {
        "pnr": "ABC123",
        "check_tasks": ["bag", "time", "seat", "fare"]
    }
    for chunk in graph.stream(input_state, cfg, stream_mode="updates"):
        print(chunk)
