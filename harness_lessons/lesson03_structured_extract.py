from pathlib import Path
from pydantic import BaseModel, Field
from deepseek_harness import DeepSeekHarness

# 定义我们业务需要的抽取结构（航司改签场景）
class PassengerIntent(BaseModel):
    intent: str = Field(
        description="旅客诉求：只能是 改签 / 退票 / 行李咨询 / 航班查询 / 其他"
    )
    pnr: str | None = Field(description="PNR 编码，如果没提到就返回 null")
    has_infant: bool = Field(description="旅客是否携带婴儿")
    raw_note: str | None = Field(description="旅客额外补充说明")


def main():
    dsh_home = Path("./.dsh_home_lesson03").resolve()
    workspace = Path("./workspace_lesson03").resolve()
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
        session_id = "extract-001"

        # 提示词：要求按 schema 抽取
        prompt = """
你是航空客服意图抽取器。
根据用户原话，提取信息，严格输出 JSON，不要额外解释。
schema：
{
  "intent": "改签 / 退票 / 行李咨询 / 航班查询 / 其他",
  "pnr": "PNR字符串或者null",
  "has_infant": true/false,
  "raw_note": "补充描述或者null"
}
用户原话：我想把 ABC789 这个票改签到后天，我带了婴儿
"""
        result = harness.run(prompt, session_id=session_id)
        print("=== 原始模型返回文本 ===")
        print(result.final_response)

        # 解析成 Pydantic 对象
        extracted = PassengerIntent.model_validate_json(result.final_response)
        print("\n=== 结构化解析结果 ===")
        print(f"意图：{extracted.intent}")
        print(f"PNR：{extracted.pnr}")
        print(f"带婴儿：{extracted.has_infant}")
        print(f"备注：{extracted.raw_note}")

if __name__ == "__main__":
    main()
