# lesson_a3_gen_options.py
from pathlib import Path
from deepseek_harness import DeepSeekHarness

DSH_HOME = Path("./.dsh_xing_demo").resolve()
WORKSPACE = Path("./workspace_a3").resolve()
WORKSPACE.mkdir(exist_ok=True)

SESSION_ID = "demo-a3-001"

def main():
    # 构造 Harness 时传入模型侧参数（参考官方样例）
    with DeepSeekHarness(
        dsh_home=str(DSH_HOME),
        cwd=str(WORKSPACE),
        profile="sdk-minimal",
        provider="deepseek-official",
        model="deepseek-v4-flash",
        max_tokens=4096,
        reasoning_effort="low",
    ) as harness:
        res1 = harness.run(
            "简单说改签需要哪些信息",
            session_id=SESSION_ID
        )
        print("【max_tokens + reasoning_effort 示例】\n", res1.final_response)

if __name__ == "__main__":
    main()
