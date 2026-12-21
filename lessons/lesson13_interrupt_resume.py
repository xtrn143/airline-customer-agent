from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import interrupt, Command


class State(TypedDict):
    pnr: str | None
    proposal: str | None
    final_result: str | None


def validate_ticket_node(state: State):
    print("\n[业务校验] 已查到PNR：", state["pnr"])
    # 模拟业务：算出一个改签方案，但是必须用户确认
    proposal = "可以免费改签至 12.20 CA1234"
    # 暂停，向用户询问确认
    user_confirm = interrupt(f"系统方案：{proposal}，是否确认改签？请输入 yes / no")
    # 中断恢复之后，代码从这一行继续执行，user_confirm 就是外部传进来的值
    if user_confirm == "yes":
        return {"final_result": "改签受理成功"}
    else:
        return {"final_result": "用户放弃改签"}


def output_result_node(state: State):
    print("[结果] ", state["final_result"])
    return {}


builder = StateGraph(State)
builder.add_node("validate_ticket", validate_ticket_node)
builder.add_node("output_result", output_result_node)

builder.add_edge(START, "validate_ticket")
builder.add_edge("validate_ticket", "output_result")
builder.add_edge("output_result", END)

graph = builder.compile(checkpointer=MemorySaver())


if __name__ == "__main__":
    thread_cfg = {"configurable": {"thread_id": "ticket-001"}}

    # 第一次调用：走到 interrupt，暂停
    print("==== 第一次 invoke，触发中断 ====")
    res = graph.invoke({"pnr": "ABC123"}, thread_cfg)
    print("invoke 返回（中断快照）：", res)

    # 获取最新快照，看中断信息
    snapshot = graph.get_state(thread_cfg)
    print("\n快照里的中断信息：", snapshot.interrupts)

    # 模拟用户输入 yes，恢复执行
    print("\n==== 使用 resume 恢复流程 ====")
    final = graph.invoke(Command(resume="yes"), thread_cfg)
    print("最终返回：", final)
