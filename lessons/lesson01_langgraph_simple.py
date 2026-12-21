from langgraph.graph import StateGraph, START, END
from pydantic import BaseModel

# 定义状态结构，相当于会话上下文
class State(BaseModel):
    message: str

# 节点函数：接收 state，返回要合并进 state 的字段
def echo_node(state: State):
    return {"message": f"航司客服收到消息: {state.message}"}

builder = StateGraph(State)
builder.add_node("echo", echo_node)
builder.add_edge(START, "echo")
builder.add_edge("echo", END)

graph = builder.compile()

if __name__ == "__main__":
    result = graph.invoke({"message": "hello airline bot"})
    print(result)
