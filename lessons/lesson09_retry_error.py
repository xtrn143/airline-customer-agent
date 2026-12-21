from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import RetryPolicy
from langgraph.errors import NodeError
from pydantic import BaseModel
import random


class State(BaseModel):
    pnr: str | None = None
    remote_result: str | None = None
    error_msg: str | None = None


def remote_api_node(state: State):
    """模拟不稳定的外部校验接口"""
    r = random.random()
    if r < 0.5:
        raise ConnectionError("网络抖动，调用外部校验接口超时")
    if r < 0.8:
        raise ValueError("PNR 格式非法，不允许重试")
    return {"remote_result": f"PNR {state.pnr} 校验成功"}


def handle_error_node(state: State, error: NodeError):
    """error_handler 可以接收 error 参数拿到异常信息"""
    return {"error_msg": f"调用校验服务失败：{error.error}"}


# 新版参数：max_attempts、retry_on、initial_interval、backoff_factor
retry_policy = RetryPolicy(
    max_attempts=3,
    retry_on=[ConnectionError],
    initial_interval=0.5,
    backoff_factor=1.0,
)


def success_node(state: State):
    print(f"✅ {state.remote_result}")
    return {}


def route_after_call(state: State):
    if state.error_msg:
        return END
    return "success_node"


builder = StateGraph(State)

builder.add_node(
    "remote_call",
    remote_api_node,
    retry_policy=retry_policy,
    error_handler=handle_error_node,
)
builder.add_node("success_node", success_node)

builder.add_edge(START, "remote_call")
builder.add_conditional_edges("remote_call", route_after_call)
builder.add_edge("success_node", END)

graph = builder.compile(checkpointer=MemorySaver())


if __name__ == "__main__":
    config = {"configurable": {"thread_id": "retry-001"}}
    print("==== 开始调用带重试的远程校验 ====")
    for chunk in graph.stream({"pnr": "ABC123"}, config, stream_mode="updates"):
        print("chunk:", chunk)
