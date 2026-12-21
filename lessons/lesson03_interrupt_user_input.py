from langgraph.graph import StateGraph, START, END
from langgraph.types import interrupt, Command
from langgraph.checkpoint.memory import MemorySaver
from pydantic import BaseModel


class State(BaseModel):
    prompt: str | None = None
    user_reply: str | None = None


def ask_for_pnr_node(state: State):
    prompt_text = "请输入您的 PNR 编号"
    reply = interrupt(prompt_text)
    return {
        "prompt": prompt_text,
        "user_reply": reply
    }


builder = StateGraph(State)
builder.add_node("ask_pnr", ask_for_pnr_node)
builder.add_edge(START, "ask_pnr")
builder.add_edge("ask_pnr", END)

# 内存检查点，给练习用
checkpointer = MemorySaver()
graph = builder.compile(checkpointer=checkpointer)


if __name__ == "__main__":
    thread_config = {"configurable": {"thread_id": "user-001"}}

    print("==== 发起请求，等待用户输入 ====")
    snapshot = graph.invoke({"prompt": None, "user_reply": None}, thread_config)
    print("中断返回快照：", snapshot)

    print("\n==== 模拟用户输入 ABC999，恢复执行 ====")
    final_state = graph.invoke(Command(resume="ABC999"), thread_config)
    print("最终 state：", final_state)
