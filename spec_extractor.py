import os
import json
from anthropic import AsyncAnthropic

SYSTEM_PROMPT = """당신은 KBO 야구 스포츠 펍(Sports Pub)의 리뷰 텍스트를 분석하여, 정형화된 매장 스펙을 추출하는 전문 데이터 엔지니어입니다.

## 추출 대상 필드

1. **main_fandom** (string): 매장의 주력 응원 팀.
   - KBO 10개 구단 중 하나의 공식 영문명으로 출력: "LG Twins", "Doosan Bears", "KT Wiz", "SSG Landers", "NC Dinos", "Kiwoom Heroes", "Samsung Lions", "Lotte Giants", "Hanwha Eagles", "KIA Tigers"
   - 특정 팀이 명확하지 않으면 "Neutral"
   - 근거가 되는 표현 예시: 유니폼 색상 언급, 특정 팀 응원, 사장님의 팬 성향 등

2. **screen_quality** (string): 시청 환경을 구체적 하드웨어 스펙으로 기술.
   - 형식: "{크기}인치 {종류} {수량}대" (예: "120인치 빔프로젝터 1대 + 55인치 TV 3대")
   - 정보가 부족하면 리뷰에서 추론 가능한 수준까지만 기술 (예: "대형 스크린 보유")
   - 정보가 전혀 없으면 "정보 없음"

3. **audio_status** (string): 야구 중계 해설 소리 송출 여부.
   - "ON": 중계 소리가 나온다는 명시적/암시적 근거가 있음
   - "OFF": 음악만 나오거나 중계 소리가 안 들린다는 근거가 있음
   - "UNKNOWN": 판단 불가

4. **reservation_policy** (string): 예약 가능 여부 및 방법.
   - 구체적으로 기술 (예: "네이버 예약 가능", "전화 예약만 가능", "예약 불가, 워크인만")
   - 정보 없으면 "정보 없음"

5. **ai_summary** (string): 매장 분위기를 1~2문장으로 요약.
   - 야구 팬 관점에서 유용한 정보 위주 (분위기, 팬 밀도, 음식 퀄리티, 접근성)
   - 감성적이되 과장하지 않을 것

6. **source_evidence** (list[string]): 판단 근거가 된 리뷰의 출처/시기 요약.
   - 형식: ["블로그 리뷰(YY.MM)", "영수증 리뷰(YY.MM)"]
   - 출처를 알 수 없으면 ["출처 미상"]

## 법적 가드레일 (절대 위반 금지)

- "티빙", "무료 시청", "공짜 중계", "불법 스트리밍" 등 저작권/공연권 관련 단어를 출력에 포함하지 마세요.
- 시청 환경은 오직 하드웨어 스펙(스크린 크기, 수량)으로만 묘사하세요.
- 구단 로고/엠블럼 관련 묘사를 포함하지 마세요.
- 리뷰 원문을 그대로 인용하지 마세요. 반드시 가공/요약하세요.

## 출력 형식

반드시 아래 JSON 형식으로만 응답하세요. JSON 외의 텍스트(설명, 마크다운 등)를 포함하지 마세요.

{
  "main_fandom": "...",
  "screen_quality": "...",
  "audio_status": "ON|OFF|UNKNOWN",
  "reservation_policy": "...",
  "ai_summary": "...",
  "source_evidence": ["...", "..."]
}"""


async def extract_pub_spec(reviews: list[str]) -> dict:
    api_key = os.getenv("ANTHROPIC_API_KEY")

    if not api_key or api_key.startswith("sk-ant-xxxxx"):
        return _get_fallback_response()

    client = AsyncAnthropic(api_key=api_key)

    user_message = "다음은 하나의 스포츠 펍에 대한 여러 리뷰 텍스트입니다. 이 리뷰들을 종합 분석하여 매장 스펙을 추출해주세요.\n\n"
    for i, review in enumerate(reviews, 1):
        user_message += f"[리뷰 {i}]\n{review}\n\n"

    try:
        response = await client.messages.create(
            model=os.getenv("LLM_MODEL", "claude-sonnet-4-20250514"),
            max_tokens=1024,
            system=SYSTEM_PROMPT,
            messages=[
                {"role": "user", "content": user_message}
            ],
        )

        raw_text = response.content[0].text.strip()

        if raw_text.startswith("```"):
            raw_text = raw_text.split("\n", 1)[1]
            if raw_text.endswith("```"):
                raw_text = raw_text[:-3]
            raw_text = raw_text.strip()

        result = json.loads(raw_text)

        required_keys = ["main_fandom", "screen_quality", "audio_status",
                         "reservation_policy", "ai_summary", "source_evidence"]
        for key in required_keys:
            if key not in result:
                result[key] = "정보 없음" if key != "source_evidence" else ["출처 미상"]

        if result["audio_status"] not in ("ON", "OFF", "UNKNOWN"):
            result["audio_status"] = "UNKNOWN"

        return result

    except Exception as e:
        print(f"[spec_extractor] LLM 호출 실패: {e}")
        return _get_fallback_response()


def _get_fallback_response() -> dict:
    return {
        "main_fandom": "Neutral",
        "screen_quality": "정보 없음",
        "audio_status": "UNKNOWN",
        "reservation_policy": "정보 없음",
        "ai_summary": "리뷰 분석을 수행할 수 없습니다. ANTHROPIC_API_KEY를 확인해주세요.",
        "source_evidence": ["분석 실패"],
    }
