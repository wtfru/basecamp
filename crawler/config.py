import os

NAVER_CLIENT_ID = os.getenv("NAVER_CLIENT_ID", "")
NAVER_CLIENT_SECRET = os.getenv("NAVER_CLIENT_SECRET", "")

CRAWL_DELAY_MIN = float(os.getenv("CRAWL_DELAY_MIN", "2.0"))
CRAWL_DELAY_MAX = float(os.getenv("CRAWL_DELAY_MAX", "4.0"))
CRAWL_MAX_PAGES_PER_KEYWORD = int(os.getenv("CRAWL_MAX_PAGES_PER_KEYWORD", "10"))
LLM_FILTER_BATCH_SIZE = int(os.getenv("LLM_FILTER_BATCH_SIZE", "10"))

LLM_MODEL = os.getenv("LLM_MODEL", "claude-sonnet-4-20250514")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")

PROGRESS_FILE = "data/crawl_log/progress.json"
PHASE1_URLS_FILE = "data/crawl_log/phase1_urls.json"
PHASE2_BODIES_FILE = "data/crawl_log/phase2_bodies.jsonl"
PHASE3_FILTERED_FILE = "data/crawl_log/phase3_filtered.jsonl"
PHASE3_CLUSTERS_FILE = "data/crawl_log/phase3_clusters.json"
ERRORS_LOG_FILE = "data/crawl_log/errors.log"

CONSECUTIVE_FAIL_PAUSE = 60
CONSECUTIVE_FAIL_THRESHOLD = 5
CONSECUTIVE_FAIL_SKIP_THRESHOLD = 10

LLM_RETRY_COUNT = 3

SEARCH_KEYWORDS = [
    "야구 보는 술집",
    "야구 중계 펍",
    "야구 중계 맥주",
    "스포츠바 야구",
    "스포츠 펍 야구",
    "야구 보는 호프",
    "야구 경기 보는 곳",
    "야구 보면서 맥주",
    "잠실 야구 술집",
    "강남 스포츠바",
    "홍대 야구 펍",
    "건대 스포츠바",
    "신촌 야구 보는 곳",
    "종로 스포츠펍",
    "이태원 스포츠바",
    "영등포 야구 술집",
    "신림 스포츠바",
    "합정 야구 펍",
    "수원 스포츠바",
    "인천 야구 펍",
    "분당 스포츠바",
    "일산 야구 술집",
    "LG 트윈스 응원 술집",
    "두산 베어스 모여서 보는 곳",
    "KT 위즈 응원 펍",
    "SSG 랜더스 술집",
    "키움 히어로즈 응원",
    "한화 이글스 서울 모임",
    "삼성 라이온즈 서울 술집",
    "롯데 자이언츠 서울 펍",
    "KIA 타이거즈 서울 술집",
    "NC 다이노스 술집",
]
