from pathlib import Path
from deepseek_harness import DeepSeekHarness

def main():
    # 建立隔离目录（codespace 内相对路径）
    dsh_home = Path("./.dsh_home_lesson01").resolve()
    workspace = Path("./workspace_lesson01").resolve()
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
        # 同一个 session_id 维持上下文
        session_id = "customer-005"
        prompt = "你是航空公司客服，简单回答：改签需要什么信息？"

        try:
            result = harness.run(prompt, session_id=session_id)
            print("final_response:", result.final_response)
        except Exception as e:
            import traceback
            traceback.print_exc()


if __name__ == "__main__":
    main()
