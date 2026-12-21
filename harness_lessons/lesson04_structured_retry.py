from pathlib import Path
from pydantic import BaseModel, Field, ValidationError
from deepseek_harness import DeepSeekHarness

class PassengerIntent(BaseModel):
    intent: str = Field(
        description="旅客诉求，只能选：改签 / 退票 / 行李咨询 / 航班查询 / 其他"
    )
    pnr: str | None = Field(description="PNR 编码，没有则为 null")
    has_infant: bool = Field(description="是否携带婴儿")
    raw_note: str | None = Field(description="额外备注，没有则为 null")


def clean_json_text(text: str) -> str:
    import re
    match = re.search(r"```json\s*([\s\S]*?)\s*```", text)
    if match:
        return match.group(1).strip()
    return text.strip()


def extract_with_retry(harness, session_id: str, user_text: str, max_retry: int = 2):
    # 这里 schema 的大括号全部保留，不再交给 format 解析
    base_prompt = """
你是航空客服意图抽取器。
严格输出纯 JSON，不要解释、不要 markdown、不要多余文字。
允许的 intent：改签 / 退票 / 行李咨询 / 航班查询 / 其他。
schema：
{
  "intent": "字符串",
  "pnr": "字符串或者null",
  "has_infant": true / false,
  "raw_note": "字符串或者null"
}
用户原话：
"""
    error_msg = ""
    for attempt in range(max_retry + 1):
        prompt = base_prompt + user_text
        if error_msg:
            prompt += f"\n上一次输出校验失败，错误：{error_msg}，请修正后重新输出合法 JSON。"

        result = harness.run(prompt, session_id=session_id)
        raw = result.final_response
        if not raw:
            error_msg = "返回内容为空"
            continue

        try:
            json_str = clean_json_text(raw)
            obj = PassengerIntent.model_validate_json(json_str)
            return obj
        except ValidationError as e:
            error_msg = str(e)
            print(f"【第 {attempt+1} 次校验失败】{error_msg}")
    return None


def main():
    dsh_home = Path("./.dsh_home_lesson04").resolve()
    workspace = Path("./workspace_lesson04").resolve()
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
        sid = "retry-demo-001"
        passenger_input = "我要改签，PNR 是 KLM888，带小宝宝"

        res = extract_with_retry(harness, sid, passenger_input, max_retry=2)
        if res:
            print("\n✅ 抽取成功：")
            print(res.model_dump_json(indent=2))
        else:
            print("\n❌ 多次重试失败，触发兜底：转接人工客服")


if __name__ == "__main__":
    main()
