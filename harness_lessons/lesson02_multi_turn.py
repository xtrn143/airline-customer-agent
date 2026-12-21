from pathlib import Path
from deepseek_harness import DeepSeekHarness

def main():
    dsh_home = Path("./.dsh_home_lesson02").resolve()
    workspace = Path("./workspace_lesson02").resolve()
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
        session_a = "passenger-001"
        session_b = "passenger-002"

        print("==== Session A（旅客1）第一轮 ====")
        r1 = harness.run("我想改签机票", session_id=session_a)
        print(r1.final_response)

        print("\n==== Session A（旅客1）第二轮，继续上下文 ====")
        r2 = harness.run("我的PNR是 ABC123", session_id=session_a)
        print(r2.final_response)

        print("\n==== Session B（旅客2）新会话，不知道前面信息 ====")
        r3 = harness.run("帮我确认PNR", session_id=session_b)
        print(r3.final_response)

if __name__ == "__main__":
    main()
