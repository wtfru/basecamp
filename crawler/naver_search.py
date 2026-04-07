import re
import httpx
from crawler.config import (
    NAVER_CLIENT_ID, NAVER_CLIENT_SECRET,
    CRAWL_DELAY_MIN, CRAWL_DELAY_MAX, CRAWL_MAX_PAGES_PER_KEYWORD,
)
from crawler.utils import polite_delay, log_error, setup_logger

logger = setup_logger()


def _strip_html(text: str) -> str:
    return re.sub(r"<[^>]+>", "", text).strip()


async def search_blog(query: str, display: int = 100, start: int = 1, sort: str = "sim") -> dict:
    if not NAVER_CLIENT_ID or not NAVER_CLIENT_SECRET:
        raise ValueError("NAVER_CLIENT_ID와 NAVER_CLIENT_SECRET 환경변수가 설정되지 않았습니다.")

    url = "https://openapi.naver.com/v1/search/blog.json"
    headers = {
        "X-Naver-Client-Id": NAVER_CLIENT_ID,
        "X-Naver-Client-Secret": NAVER_CLIENT_SECRET,
    }
    params = {
        "query": query,
        "display": min(display, 100),
        "start": min(start, 1000),
        "sort": sort,
    }

    async with httpx.AsyncClient(timeout=15) as client:
        response = await client.get(url, headers=headers, params=params)
        if response.status_code == 429:
            raise httpx.HTTPStatusError("Rate limited", request=response.request, response=response)
        response.raise_for_status()
        return response.json()


async def collect_blog_urls(keywords: list[str], max_pages: int = None) -> list[dict]:
    if max_pages is None:
        max_pages = CRAWL_MAX_PAGES_PER_KEYWORD

    seen_urls = set()
    results = []
    consecutive_fails = 0

    for ki, keyword in enumerate(keywords):
        logger.info(f"[Phase1] 키워드 {ki+1}/{len(keywords)}: '{keyword}'")

        for page in range(max_pages):
            start = page * 100 + 1
            if start > 1000:
                break

            try:
                data = await search_blog(keyword, display=100, start=start, sort="sim")
                items = data.get("items", [])
                consecutive_fails = 0

                if not items:
                    break

                for item in items:
                    url = item.get("link", "")
                    if url in seen_urls:
                        continue
                    seen_urls.add(url)

                    results.append({
                        "url": url,
                        "title": _strip_html(item.get("title", "")),
                        "description": _strip_html(item.get("description", "")),
                        "postdate": item.get("postdate", ""),
                        "keyword": keyword,
                    })

                logger.info(f"  페이지 {page+1}: {len(items)}건 (누적 고유: {len(results)})")

                if len(items) < 100:
                    break

                await polite_delay(CRAWL_DELAY_MIN, CRAWL_DELAY_MAX)

            except ValueError:
                raise
            except Exception as e:
                consecutive_fails += 1
                log_error(f"blog_search failed: keyword='{keyword}', page={page+1}, error={e}")
                logger.warning(f"  검색 실패 (연속 {consecutive_fails}회): {e}")

                if consecutive_fails >= 10:
                    logger.warning(f"  연속 10회 실패 - 키워드 '{keyword}' 스킵")
                    break
                elif consecutive_fails >= 5:
                    logger.info(f"  연속 5회 실패 - 60초 대기")
                    import asyncio
                    await asyncio.sleep(60)

                await polite_delay(CRAWL_DELAY_MIN, CRAWL_DELAY_MAX)

        await polite_delay(CRAWL_DELAY_MIN, CRAWL_DELAY_MAX)

    logger.info(f"[Phase1] 완료: 전체 {len(seen_urls)}개 고유 URL 수집")
    return results
