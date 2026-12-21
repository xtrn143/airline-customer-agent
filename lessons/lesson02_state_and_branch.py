from langgraph.graph import StateGraph, START, END
from pydantic import BaseModel

# 状态：保存输入航班、校验结果
class State(BaseModel):
    input_flight: str
    validate_ok: bool | None = None
    validate_msg: str | None = None


def validate_flight_node(state: State):
    """校验节点：模拟业务校验插件"""
    flight = state.input_flight
    # 模拟规则：CA 开头的航班允许改签，其他不允许
    if flight.startswith("CA"):
        return {
            "validate_ok": True,
            "validate_msg": "航班校验通过，可以继续改签流程"
        }
    else:
        return {
            "validate_ok": False,
            "validate_msg": "该航班不支持自助改签，请联系人工客服"
        }


def route_validate(state: State):
    """路由函数：决定下一站去哪里"""
    if state.validate_ok:
        return "pass_node"
    else:
        return "block_node"


def pass_node(state: State):
    """校验通过分支节点"""
    print(f"【通过分支】{state.validate_msg}")
    return {}


def block_node(state: State):
    """校验拦截分支节点"""
    print(f"【拦截分支】{state.validate_msg}")
    return {}


# 搭建图
builder = StateGraph(State)
builder.add_node("validate", validate_flight_node)
builder.add_node("pass_node", pass_node)
builder.add_node("block_node", block_node)

# 起点 → 校验节点
builder.add_edge(START, "validate")

# 条件边：从 validate 出来，走 route_validate 函数做路由
builder.add_conditional_edges("validate", route_validate)

# 两条分支最后都走向结束
builder.add_edge("pass_node", END)
builder.add_edge("block_node", END)

graph = builder.compile()


if __name__ == "__main__":
    print("=== 测试 1：CA1234（应该通过） ===")
    graph.invoke({"input_flight": "CA1234"})

    print("\n=== 测试 2：MU5678（应该拦截） ===")
    graph.invoke({"input_flight": "MU5678"})
