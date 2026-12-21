from pathlib import Path
from deepseek_harness import DeepSeekHarness

DSH_HOME = Path("./.dsh_a6_plugin").resolve()
WORKSPACE = Path("./workspace_a6").resolve()
WORKSPACE.mkdir(exist_ok=True)

def on_notify(notification):
    # 官方：notification.method、notification.payload
    print(f"[notify method] {notification.method}")
    if notification.method == "session.event":
        evt = notification.payload.get("event", {})
        print(f"  event type: {evt.get('type')}")
    # 按需打印完整 payload 调试
    # print(notification.payload)

def main():
    with DeepSeekHarness(
        provider="deepseek-official",
        model="deepseek-chat",
        max_tokens=1024,
        cwd=str(WORKSPACE),
        dsh_home=str(DSH_HOME),
        profile="sdk",  # 换成 sdk 完整版，工具更多
        # patches 如果你确实有合法 patch 再传，这里先去掉，避免加载失败
    ) as harness:
        session_id = "a6-session-001"
        result = harness.run(
            "简单回答：改签需要哪些材料",
            session_id=session_id,
            on_notification=on_notify,
        )

        print("\n==== final result ====")
        print(result.final_response)
        print("finish_reason:", result.finish_reason)

        # 官方推荐：跑完之后查看事件
        print("\n==== root events ====")
        for e in result.events:
            print(e.get("type"), e)

if __name__ == "__main__":
    main()
