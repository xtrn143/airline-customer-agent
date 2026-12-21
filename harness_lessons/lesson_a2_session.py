# lesson_a2_session.py
from pathlib import Path
from deepseek_harness import DeepSeekHarness

DSH_HOME = Path("./.dsh_xing_demo").resolve()
WORKSPACE = Path("./workspace_a2").resolve()
WORKSPACE.mkdir(exist_ok=True)

SESSION_ID = "demo-session-001"

def main():
    with DeepSeekHarness(
        dsh_home=str(DSH_HOME),
        cwd=str(WORKSPACE),
        profile="sdk-minimal",
        provider="deepseek-official",
        model="deepseek-v4-flash",
    ) as harness:
        print("==== 第一轮提问 ====")
        res1 = harness.run(
            "我叫张三",
            session_id=SESSION_ID
        )
        print("assistant:", res1.final_response)

        print("\n==== 第二轮提问（依赖上文） ====")
        res2 = harness.run(
            "我叫什么名字？",
            session_id=SESSION_ID
        )
        print("assistant:", res2.final_response)

        print("\n==== 新开独立会话（不知道我的名字） ====")
        res3 = harness.run(
            "我叫什么名字？",
            session_id="demo-session-002"
        )
        print("assistant:", res3.final_response)

if __name__ == "__main__":
    main()
