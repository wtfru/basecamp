import random
import asyncio
import logging
import os
from datetime import datetime

USER_AGENTS = [
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
    "Mozilla/5.0 (Linux; Android 14; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 16_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.6 Mobile/15E148 Safari/604.1",
    "Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Mobile Safari/537.36",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) CriOS/120.0.6099.119 Mobile/15E148 Safari/604.1",
]


def get_random_ua() -> str:
    return random.choice(USER_AGENTS)


async def polite_delay(min_sec: float = 2.0, max_sec: float = 4.0):
    delay = random.uniform(min_sec, max_sec)
    await asyncio.sleep(delay)


def get_httpx_headers() -> dict:
    return {
        "User-Agent": get_random_ua(),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7",
        "Accept-Encoding": "gzip, deflate",
        "Connection": "keep-alive",
    }


def katec_to_wgs84(x: float, y: float) -> tuple[float, float]:
    lng = x / 10000000.0
    lat = y / 10000000.0

    if 120.0 < lng < 135.0 and 33.0 < lat < 43.0:
        return (lat, lng)

    lat_approx = (y - 600000) / 1000000 * 0.8975 + 37.0
    lng_approx = (x - 200000) / 1000000 * 1.1278 + 127.0

    if 33.0 < lat_approx < 43.0 and 120.0 < lng_approx < 135.0:
        return (lat_approx, lng_approx)

    return (37.5665, 126.9780)


DISTRICT_COORDS = {
    "강남구": (37.5172, 127.0473), "강동구": (37.5301, 127.1238),
    "강북구": (37.6396, 127.0257), "강서구": (37.5510, 126.8495),
    "관악구": (37.4784, 126.9516), "광진구": (37.5385, 127.0823),
    "구로구": (37.4955, 126.8874), "금천구": (37.4568, 126.8954),
    "노원구": (37.6542, 127.0568), "도봉구": (37.6688, 127.0471),
    "동대문구": (37.5744, 127.0396), "동작구": (37.5124, 126.9394),
    "마포구": (37.5638, 126.9084), "서대문구": (37.5791, 126.9368),
    "서초구": (37.4837, 127.0324), "성동구": (37.5634, 127.0371),
    "성북구": (37.5894, 127.0167), "송파구": (37.5146, 127.1059),
    "양천구": (37.5170, 126.8665), "영등포구": (37.5264, 126.8962),
    "용산구": (37.5324, 126.9906), "은평구": (37.6027, 126.9291),
    "종로구": (37.5735, 126.9790), "중구": (37.5641, 126.9979),
    "중랑구": (37.6063, 127.0926),
    "수원시": (37.2636, 127.0286), "성남시": (37.4200, 127.1267),
    "분당구": (37.3825, 127.1200), "인천시": (37.4563, 126.7052),
    "일산": (37.6584, 126.8320), "고양시": (37.6584, 126.8320),
    "부천시": (37.5034, 126.7660), "안양시": (37.3943, 126.9568),
    "용인시": (37.2411, 127.1775), "화성시": (37.1995, 126.8313),
}


def address_to_coords(address: str) -> tuple[float, float] | None:
    if not address:
        return None
    for district, coords in DISTRICT_COORDS.items():
        if district in address:
            return coords
    return None


def setup_logger(name: str = "basecamp_crawler") -> logging.Logger:
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger
    logger.setLevel(logging.INFO)

    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_fmt = logging.Formatter("[%(asctime)s] %(levelname)s - %(message)s", datefmt="%H:%M:%S")
    console_handler.setFormatter(console_fmt)
    logger.addHandler(console_handler)

    os.makedirs("data/crawl_log", exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    file_handler = logging.FileHandler(f"data/crawl_log/run_{timestamp}.log", encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_fmt = logging.Formatter("[%(asctime)s] %(levelname)s - %(message)s")
    file_handler.setFormatter(file_fmt)
    logger.addHandler(file_handler)

    return logger


def log_error(message: str):
    os.makedirs("data/crawl_log", exist_ok=True)
    timestamp = datetime.now().isoformat()
    with open("data/crawl_log/errors.log", "a", encoding="utf-8") as f:
        f.write(f"[{timestamp}] {message}\n")
