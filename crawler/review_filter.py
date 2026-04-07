import os
import json
from anthropic import AsyncAnthropic
from crawler.config import ANTHROPIC_API_KEY, LLM_MODEL, LLM_FILTER_BATCH_SIZE, LLM_RETRY_COUNT
from crawler.utils import log_error, setup_logger

logger = setup_logger()

FILTER_SYSTEM_PROMPT = """당신은 텍스트 분류 전문가입니다.

주어진 블로그 리뷰 텍스트들을 읽고, 아래 조건을 **하나라도** 만족하는 리뷰의 번호를 JSON 배열로 반환하세요.

조건:
1. 야구 경기를 시청할 수 있는 매장(술집, 펍, 호프, 스포츠바 등)에 대한 방문 리뷰
2. 매장에서 야구 중계를 보는 경험이 언급됨
3. 특정 KBO 구단 팬들이 모이는 매장에 대한 리뷰
4. 매장의 스크린/TV/빔프로젝터로 스포츠를 시청하는 내용

조건을 만족하지 않는 리뷰:
- 야구장 직관 후기 (매장이 아닌 경기장)
- 야구와 무관한 일반 음식점/술집 리뷰
- 야구 용품/의류 구매 후기
- 야구 관련 뉴스/칼럼

반드시 JSON 배열만 출력하세요. 예: [1, 3, 7]
해당하는 리뷰가 없으면: []"""

PUB_NAME_SYSTEM_PROMPT = """다음 블로그 리뷰에서 방문한 매장(술집/펍/스포츠바)의 이름을 추출하세요.
매장명만 출력하세요. 매장명을 알 수 없으면 'UNKNOWN'을 출력하세요.
여러 매장이 언급되었으면 주로 리뷰하는 매장 하나만 출력하세요."""


def _keyword_fallback_filter(reviews: list[dict]) -> list[dict]:
    KEYWORDS = [
        "야구", "중계", "경기", "스크린", "빔", "프로젝터", "TV", "티비",
        "응원", "KBO", "트윈스", "베어스", "위즈", "랜더스", "다이노스",
        "히어로즈", "라이온즈", "자이언츠", "이글스", "타이거즈",
        "스포츠바", "스포츠펍", "호프", "펍", "맥주",
        "득점", "홈런", "이닝", "직관", "원정",
    ]
    result = []
    for review in reviews:
        text = (review.get("title", "") + " " + review.get("body", "")).lower()
        match_count = sum(1 for kw in KEYWORDS if kw.lower() in text)
        if match_count >= 2:
            result.append(review)
    return result


async def _llm_filter_batch(batch: list[dict], client: AsyncAnthropic) -> list[int]:
    user_message = ""
    for i, review in enumerate(batch, 1):
        body_preview = review.get("body", "")[:500]
        user_message += f"[리뷰 {i}]\n제목: {review.get('title', '')}\n본문: {body_preview}\n\n"

    for attempt in range(LLM_RETRY_COUNT):
        try:
            response = await client.messages.create(
                model=LLM_MODEL,
                max_tokens=256,
                system=FILTER_SYSTEM_PROMPT,
                messages=[{"role": "user", "content": user_message}],
            )
            raw = response.content[0].text.strip()
            if raw.startswith("```"):
                raw = raw.split("\n", 1)[1]
                if raw.endswith("```"):
                    raw = raw[:-3]
                raw = raw.strip()
            indices = json.loads(raw)
            if isinstance(indices, list):
                return [i for i in indices if isinstance(i, int) and 1 <= i <= len(batch)]
            return []
        except Exception as e:
            log_error(f"llm_filter_batch attempt {attempt+1} failed: {e}")
            if attempt < LLM_RETRY_COUNT - 1:
                import asyncio
                await asyncio.sleep(2 ** (attempt + 1))
    return []


async def filter_reviews(reviews: list[dict]) -> list[dict]:
    if not reviews:
        return []

    api_key = ANTHROPIC_API_KEY
    if not api_key or api_key.startswith("sk-ant-xxxxx"):
        logger.info("[ReviewFilter] API 키 없음 - 키워드 폴백 필터 사용")
        filtered = _keyword_fallback_filter(reviews)
        logger.info(f"[ReviewFilter] 키워드 필터: {len(reviews)} → {len(filtered)}")
        return filtered

    client = AsyncAnthropic(api_key=api_key)
    passed = []

    for i in range(0, len(reviews), LLM_FILTER_BATCH_SIZE):
        batch = reviews[i:i + LLM_FILTER_BATCH_SIZE]
        batch_num = i // LLM_FILTER_BATCH_SIZE + 1
        total_batches = (len(reviews) + LLM_FILTER_BATCH_SIZE - 1) // LLM_FILTER_BATCH_SIZE

        logger.info(f"[ReviewFilter] 배치 {batch_num}/{total_batches} ({len(batch)}건)")

        indices = await _llm_filter_batch(batch, client)
        for idx in indices:
            passed.append(batch[idx - 1])

        logger.info(f"  → {len(indices)}건 통과")

    logger.info(f"[ReviewFilter] 완료: {len(reviews)} → {len(passed)}")
    return passed


async def extract_pub_name(review_body: str, client: AsyncAnthropic) -> str:
    body_preview = review_body[:800]

    for attempt in range(LLM_RETRY_COUNT):
        try:
            response = await client.messages.create(
                model=LLM_MODEL,
                max_tokens=64,
                system=PUB_NAME_SYSTEM_PROMPT,
                messages=[{"role": "user", "content": body_preview}],
            )
            name = response.content[0].text.strip()
            name = name.strip('"').strip("'").strip()
            return name if name else "UNKNOWN"
        except Exception as e:
            log_error(f"extract_pub_name attempt {attempt+1} failed: {e}")
            if attempt < LLM_RETRY_COUNT - 1:
                import asyncio
                await asyncio.sleep(2 ** (attempt + 1))
    return "UNKNOWN"


def _fallback_extract_pub_name(review: dict) -> str:
    import re
    title = review.get("title", "")
    patterns = [
        r"['\"]([^'\"]{2,20})['\"]",
        r"【([^】]{2,20})】",
        r"\[([^\]]{2,20})\]",
    ]
    for pattern in patterns:
        match = re.search(pattern, title)
        if match:
            return match.group(1).strip()
    return "UNKNOWN"
