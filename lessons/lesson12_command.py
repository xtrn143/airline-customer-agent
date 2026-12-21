from typing import TypedDict, Annotated
import operator
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Send, Command


class State(TypedDict):
    count: int
    messages: Annotated[list, operator.add]


def start_node(state: State):
    return Command(
        # 更新状态
        update={"count": 1},
        # 下一步跳转到 count_check
        goto="count_check"
    )


def count_check(state: State):
    c = state["count"]
    if c <= 3:
        return Command(
            update={"messages": [f"当前 count = {c}，继续 +1"]},
            goto="increase"
        )
    else:
        return Command(
            update={"messages": ["计数到达上限，结束"]},
            goto=END
        )


def increase(state: State):
    new_count = state["count"] + 1
    return Command(
        update={"count": new_count},
        goto="count_check"
    )


builder = StateGraph(State)
builder.add_node("start_node", start_node)
builder.add_node("count_check", count_check)
builder.add_node("increase", increase)

builder.add_edge(START, "start_node")

graph = builder.compile(checkpointer=MemorySaver())


if __name__ == "__main__":
    cfg = {"configurable": {"thread_id": "cmd-001"}}
    for chunk in graph.stream({"count": 0, "messages": []}, cfg, stream_mode="updates"):
        print(chunk)
