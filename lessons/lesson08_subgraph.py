from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from pydantic import BaseModel


class BagResult(BaseModel):
    ok: bool | None = None
    msg: str | None = None


class TimeResult(BaseModel):
    ok: bool | None = None
    msg: str | None = None


class MainState(BaseModel):
    pnr: str | None = None
    bag_result: BagResult | None = None
    time_result: TimeResult | None = None
    final_pass: bool | None = None


# ========== 子图内部节点 ==========
def check_bag_node(state: MainState):
    print("[子图内部] 行李校验")
    ok = state.pnr.startswith("ABC")
    return {
        "bag_result": BagResult(
            ok=ok,
            msg="行李额度校验通过" if ok else "行李超重"
        )
    }


def check_time_node(state: MainState):
    print("[子图内部] 时间校验")
    ok = state.pnr.startswith("ABC")
    return {
        "time_result": TimeResult(
            ok=ok,
            msg="起飞间隔符合规则" if ok else "距离起飞时间不足"
        )
    }


def sub_aggregate_node(state: MainState):
    print("[子图内部] 汇总校验结果")
    bag_ok = state.bag_result.ok
    time_ok = state.time_result.ok
    return {"final_pass": bag_ok and time_ok}


# 构造子图
def build_flight_check_subgraph():
    sub_builder = StateGraph(MainState)
    sub_builder.add_node("check_bag", check_bag_node)
    sub_builder.add_node("check_time", check_time_node)
    sub_builder.add_node("sub_agg", sub_aggregate_node)

    sub_builder.add_edge(START, "check_bag")
    sub_builder.add_edge(START, "check_time")
    sub_builder.add_edge("check_bag", "sub_agg")
    sub_builder.add_edge("check_time", "sub_agg")
    sub_builder.add_edge("sub_agg", END)
    return sub_builder.compile()


# ========== 主图 ==========
def after_subgraph_node(state: MainState):
    if state.final_pass:
        print("✅ 主图：子图校验全部通过，允许改签")
    else:
        print("❌ 主图：子图校验失败，拒绝改签")
    return {}


main_builder = StateGraph(MainState)
# 把子图作为一个节点加入主图
main_builder.add_node("flight_check", build_flight_check_subgraph())
main_builder.add_node("after_check", after_subgraph_node)

main_builder.add_edge(START, "flight_check")
main_builder.add_edge("flight_check", "after_check")
main_builder.add_edge("after_check", END)

checkpointer = MemorySaver()
graph = main_builder.compile(checkpointer=checkpointer)


if __name__ == "__main__":
    config = {"configurable": {"thread_id": "sub-001"}}
    print("==== 调用子图校验，PNR=ABC123 ====")
    for chunk in graph.stream({"pnr": "ABC123"}, config, stream_mode="updates"):
        print("chunk:", chunk)

    print("\n==== 调用子图校验，PNR=XYZ001 ====")
    for chunk in graph.stream({"pnr": "XYZ001"}, config, stream_mode="updates"):
        print("chunk:", chunk)
