# lesson_a1_basic_run.py
from pathlib import Path
from deepseek_harness import DeepSeekHarness

# 两个独立目录：
# dsh_home：harness 存放 profile、凭据、插件、会话
# cwd / workspace：agent 能访问的工作目录
DSH_HOME = Path("./.dsh_xing_demo").resolve()
WORKSPACE = Path("./workspace_a1").resolve()
WORKSPACE.mkdir(exist_ok=True)

def main():
    with DeepSeekHarness(
        dsh_home=str(DSH_HOME),
        cwd=str(WORKSPACE),
        profile="sdk-minimal",
        provider="deepseek-official",
        model="deepseek-v4-flash",
    ) as harness:
        print("Harness runtime 已启动")
        result = harness.run(
            "简单回答：你好",
        )
        print("final_response:", result.final_response)
        print("finish_reason:", result.finish_reason)

if __name__ == "__main__":
    main()
