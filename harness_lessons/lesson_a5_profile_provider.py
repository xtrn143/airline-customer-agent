from pathlib import Path
from deepseek_harness import DeepSeekHarness

# 隔离的 dsh home，保存 profiles、session、插件
DSH_HOME = Path("./.dsh_a5_profile").resolve()
# 工作目录，agent 能访问的文件目录
WORKSPACE = Path("./workspace_a5").resolve()
WORKSPACE.mkdir(exist_ok=True)

def main():
    # 官方方式：在构造 DeepSeekHarness 时指定 profile、provider、model
    # profile 必须是 home 里已经存在的 profile（sdk / sdk-minimal 是自带）
    with DeepSeekHarness(
        dsh_home=str(DSH_HOME),
        cwd=str(WORKSPACE),
        profile="sdk-minimal",   # 使用自带 profile
        provider="deepseek-official",
        model="deepseek-chat",
        max_tokens=512,
    ) as harness:
        print(f"✅ 使用 dsh_home: {DSH_HOME}")
        print(f"✅ 选中 profile: sdk-minimal")

        # 随机一点 session_id，避免之前 session 已存在报错
        session_id = "a5-session-001"
        result = harness.run(
            "简单回答：改签可以改几次？",
            session_id=session_id,
        )

        print("\n🤖 模型返回：")
        print(result.final_response)
        print(f"\nfinish_reason: {result.finish_reason}")

if __name__ == "__main__":
    main()
