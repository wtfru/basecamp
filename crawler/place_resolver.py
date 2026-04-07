import httpx
from crawler.config import NAVER_CLIENT_ID, NAVER_CLIENT_SECRET, CRAWL_DELAY_MIN, CRAWL_DELAY_MAX
from crawler.utils import katec_to_wgs84, address_to_coords, polite_delay, log_error, setup_logger

logger = setup_logger()


async def search_local(query: str, display: int = 5) -> dict:
    if not NAVER_CLIENT_ID or not NAVER_CLIENT_SECRET:
        raise ValueError("NAVER_CLIENT_ID와 NAVER_CLIENT_SECRET 환경변수가 설정되지 않았습니다.")

    url = "https://openapi.naver.com/v1/search/local.json"
    headers = {
        "X-Naver-Client-Id": NAVER_CLIENT_ID,
        "X-Naver-Client-Secret": NAVER_CLIENT_SECRET,
    }
    params = {
        "query": query,
        "display": min(display, 5),
    }

    async with httpx.AsyncClient(timeout=15) as client:
        response = await client.get(url, headers=headers, params=params)
        response.raise_for_status()
        return response.json()


def _clean_name(name: str) -> str:
    import re
    return re.sub(r"<[^>]+>", "", name).strip()


async def resolve_place(pub_name: str, area_hint: str = "") -> dict | None:
    query = f"{area_hint} {pub_name}".strip() if area_hint else pub_name

    try:
        data = await search_local(query, display=5)
        items = data.get("items", [])

        if not items:
            if area_hint:
                data = await search_local(pub_name, display=5)
                items = data.get("items", [])
                await polite_delay(CRAWL_DELAY_MIN, CRAWL_DELAY_MAX)
            if not items:
                logger.debug(f"[PlaceResolver] 검색 결과 없음: '{query}'")
                return None

        best = None
        pub_name_clean = pub_name.replace(" ", "").lower()
        for item in items:
            item_name_clean = _clean_name(item.get("title", "")).replace(" ", "").lower()
            if pub_name_clean in item_name_clean or item_name_clean in pub_name_clean:
                best = item
                break

        if not best:
            best = items[0]

        name = _clean_name(best.get("title", ""))
        road_address = best.get("roadAddress", "")
        address = best.get("address", "")
        telephone = best.get("telephone", "")
        category = best.get("category", "")

        mapx = float(best.get("mapx", 0))
        mapy = float(best.get("mapy", 0))

        lat, lng = 0.0, 0.0
        if mapx > 0 and mapy > 0:
            lat, lng = katec_to_wgs84(mapx, mapy)

        if lat == 0.0 or lng == 0.0 or not (33.0 < lat < 43.0 and 120.0 < lng < 135.0):
            coords = address_to_coords(road_address) or address_to_coords(address)
            if coords:
                lat, lng = coords

        return {
            "name": name,
            "address": address,
            "road_address": road_address,
            "lat": lat,
            "lng": lng,
            "telephone": telephone,
            "category": category,
        }

    except ValueError:
        raise
    except Exception as e:
        log_error(f"place_resolve failed: pub_name='{pub_name}', error={e}")
        logger.warning(f"[PlaceResolver] 실패: '{pub_name}' - {e}")
        return None
