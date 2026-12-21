# lesson_a4_events.py
from pathlib import Path
from deepseek_harness import DeepSeekHarness

DSH_HOME = Path("./.dsh_xing_demo").resolve()
WORKSPACE = Path("./workspace_a4").resolve()
WORKSPACE.mkdir(exist_ok=True)

SESSION_ID = "demo-a4-002"

def on_notify(notification):
    # 从自省结果确认：Notification 是 dataclass，两个字段：method、payload
    print(f"[NOTIFY] method={notification.method}")
    # payload 是字典，可以直接取里面内容
    event = notification.payload.get("event")
    if event:
        print(f"         event_type={event.get('type')}")

def main():
    with DeepSeekHarness(
        dsh_home=str(DSH_HOME),
        cwd=str(WORKSPACE),
        profile="sdk-minimal",
        provider="deepseek-official",
        model="deepseek-v4-flash",
        max_tokens=1024,
    ) as harness:
        result = harness.run(
            "简单回答：改签需要哪些信息",
            session_id=SESSION_ID,
            on_notification=on_notify
        )

        print("\n==== 结果汇总 ====")
        print("session_id:", result.session_id)
        print("finish_reason:", result.finish_reason)
        print("final_response:\n", result.final_response)

        print("\n==== 根事件列表（events 是字典列表） ====")
        for idx, ev in enumerate(result.events):
            print(f"event[{idx}] type = {ev.get('type')}")

if __name__ == "__main__":
    main()
