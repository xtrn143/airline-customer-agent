from pathlib import Path
from deepseek_harness import DeepSeekHarness

# 模拟业务工具
def check_infant_quota(flight_no: str) -> str:
    if flight_no == "MU123":
        return "航班 MU123：婴儿配额已满，无法添加婴儿旅客。"
    return f"航班 {flight_no}：婴儿配额充足，可以携带婴儿。"


def get_ticket_rule(pnr: str) -> str:
    if pnr.startswith("V"):
        return f"PNR {pnr}：特价舱票，不支持旅客自愿改签。航变非自愿场景另行判定。"
    return f"PNR {pnr}：票规允许自愿改签。"


def execute_tool(name: str, arguments: dict):
    if name == "check_infant_quota":
        return check_infant_quota(**arguments)
    elif name == "get_ticket_rule":
        return get_ticket_rule(**arguments)
    return f"未知工具：{name}"


def main():
    dsh_home = Path("./.dsh_home_lesson05").resolve()
    workspace = Path("./workspace_lesson05").resolve()
    dsh_home.mkdir(parents=True, exist_ok=True)
    workspace.mkdir(parents=True, exist_ok=True)

    with DeepSeekHarness(
        provider="deepseek-official",
        model="deepseek-v4-flash",
        profile="sdk-minimal",
        max_tokens=8192,
        dsh_home=str(dsh_home),
        cwd=str(workspace),
    ) as harness:
        session_id = "tool-demo-001"
        # 把工具定义写进提示词里面（演示用）
        user_prompt = """
你可以调用下面工具：
check_infant_quota：参数 flight_no，查询航班婴儿配额。
get_ticket_rule：参数 pnr，查询客票改签规则。
如果你需要调用工具，请输出 JSON：{"tool":"工具名","args":{"key":"value"}}
用户问题：我想改签，PNR 是 V70001，想改到 MU123，带婴儿。帮我看看行不行。
"""
        # 第一个参数直接传文本，只有 session_id 关键字参数
        result = harness.run(user_prompt, session_id=session_id)

        print("=== Harness 返回 ===")
        raw = result.final_response
        print(raw)

        # 这里你自己解析返回，如果识别到 tool 调用，再执行 execute_tool
        # 真实生产：如果要 Harness 原生托管工具循环，需要配置 cordis / 工具插件，不是 run 传 tools
        # 这个是 sdk-minimal 的限制

if __name__ == "__main__":
    main()
