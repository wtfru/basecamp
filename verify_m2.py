import asyncio
import json
import os
import sys
import re
import importlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

PASS = 0
FAIL = 0

def check(name, condition, detail=""):
    global PASS, FAIL
    if condition:
        PASS += 1
        print(f"  [PASS] {name}")
    else:
        FAIL += 1
        print(f"  [FAIL] {name} -- {detail}")


def section(title):
    print()
    print(f"=== {title} ===")


async def main():
    global PASS, FAIL

    # ============================================================
    section("1. 디렉토리 구조 검증")
    # ============================================================
    required_files = [
        "crawler/__init__.py",
        "crawler/config.py",
        "crawler/naver_search.py",
        "crawler/blog_scraper.py",
        "crawler/place_resolver.py",
        "crawler/review_filter.py",
        "crawler/pipeline.py",
        "crawler/utils.py",
        "scripts/run_crawl.py",
        "main.py",
        "models.py",
        "database.py",
        "seed_data.py",
        "spec_extractor.py",
        "requirements.txt",
        ".env.example",
        "static/index.html",
        "static/css/style.css",
        "static/js/app.js",
    ]
    for f in required_files:
        check(f"파일 존재: {f}", os.path.exists(f), "파일 없음")

    check("data/ 디렉토리", os.path.isdir("data"), "디렉토리 없음")
    check("data/crawl_log/ 디렉토리", os.path.isdir("data/crawl_log"), "디렉토리 없음")

    # ============================================================
    section("2. requirements.txt 검증")
    # ============================================================
    with open("requirements.txt", "r", encoding="utf-8") as f:
        reqs = f.read()
    check("httpx 포함", "httpx" in reqs)
    check("beautifulsoup4 포함", "beautifulsoup4" in reqs)
    check("lxml 포함", "lxml" in reqs)
    check("fastapi 유지", "fastapi" in reqs)
    check("anthropic 유지", "anthropic" in reqs)
    check("sqlalchemy 유지", "sqlalchemy" in reqs)
    check("aiosqlite 유지", "aiosqlite" in reqs)
    check("uvicorn 유지", "uvicorn" in reqs)
    check("pydantic 유지", "pydantic" in reqs)

    # ============================================================
    section("3. .env.example 검증")
    # ============================================================
    with open(".env.example", "r", encoding="utf-8") as f:
        env = f.read()
    check("ANTHROPIC_API_KEY", "ANTHROPIC_API_KEY" in env)
    check("DATABASE_URL", "DATABASE_URL" in env)
    check("NAVER_CLIENT_ID", "NAVER_CLIENT_ID" in env)
    check("NAVER_CLIENT_SECRET", "NAVER_CLIENT_SECRET" in env)
    check("CRAWL_DELAY_MIN", "CRAWL_DELAY_MIN" in env)
    check("CRAWL_DELAY_MAX", "CRAWL_DELAY_MAX" in env)
    check("CRAWL_MAX_PAGES_PER_KEYWORD", "CRAWL_MAX_PAGES_PER_KEYWORD" in env)
    check("LLM_FILTER_BATCH_SIZE", "LLM_FILTER_BATCH_SIZE" in env)
    check("LLM_MODEL", "LLM_MODEL" in env)

    # ============================================================
    section("4. models.py 스키마 변경 검증")
    # ============================================================
    with open("models.py", "r", encoding="utf-8") as f:
        models_code = f.read()
    check("Integer import", "Integer" in models_code)
    check("is_resolved 컬럼", "is_resolved" in models_code)
    check("review_count 컬럼", "review_count" in models_code)
    check("last_crawled_at 컬럼", "last_crawled_at" in models_code)
    check("crawl_version 컬럼", "crawl_version" in models_code)
    check("기존 pub_id 유지", "pub_id" in models_code)
    check("기존 main_fandom 유지", "main_fandom" in models_code)
    check("기존 PubResponse 유지", "class PubResponse" in models_code)
    check("기존 pub_to_response 유지", "def pub_to_response" in models_code)

    from models import Pub, Base
    check("Pub.is_resolved 속성", hasattr(Pub, "is_resolved"))
    check("Pub.review_count 속성", hasattr(Pub, "review_count"))
    check("Pub.last_crawled_at 속성", hasattr(Pub, "last_crawled_at"))
    check("Pub.crawl_version 속성", hasattr(Pub, "crawl_version"))

    # ============================================================
    section("5. seed_data.py 변경 검증")
    # ============================================================
    with open("seed_data.py", "r", encoding="utf-8") as f:
        seed_code = f.read()
    check("crawl_version=0 (pub-001)", "crawl_version=0" in seed_code)
    occurrences = seed_code.count("crawl_version=0")
    check("crawl_version=0 3회 (3개 더미)", occurrences == 3, f"found {occurrences}")

    # ============================================================
    section("6. crawler/config.py 검증")
    # ============================================================
    from crawler.config import (
        SEARCH_KEYWORDS, CRAWL_DELAY_MIN, CRAWL_DELAY_MAX,
        CRAWL_MAX_PAGES_PER_KEYWORD, LLM_FILTER_BATCH_SIZE,
        PROGRESS_FILE, PHASE1_URLS_FILE, PHASE2_BODIES_FILE,
        PHASE3_FILTERED_FILE, PHASE3_CLUSTERS_FILE, ERRORS_LOG_FILE,
        NAVER_CLIENT_ID, NAVER_CLIENT_SECRET, ANTHROPIC_API_KEY,
        LLM_MODEL, CONSECUTIVE_FAIL_PAUSE, CONSECUTIVE_FAIL_THRESHOLD,
        LLM_RETRY_COUNT,
    )

    check("SEARCH_KEYWORDS 개수 >= 30", len(SEARCH_KEYWORDS) >= 30, f"got {len(SEARCH_KEYWORDS)}")
    check("CRAWL_DELAY_MIN >= 2.0", CRAWL_DELAY_MIN >= 2.0, f"got {CRAWL_DELAY_MIN}")
    check("CRAWL_DELAY_MAX >= CRAWL_DELAY_MIN", CRAWL_DELAY_MAX >= CRAWL_DELAY_MIN)

    expected_keywords = [
        "야구 보는 술집", "야구 중계 펍", "스포츠바 야구",
        "잠실 야구 술집", "강남 스포츠바", "홍대 야구 펍",
        "수원 스포츠바", "인천 야구 펍",
        "LG 트윈스 응원 술집", "두산 베어스 모여서 보는 곳",
        "한화 이글스 서울 모임", "KIA 타이거즈 서울 술집",
    ]
    for kw in expected_keywords:
        check(f"키워드 포함: '{kw}'", kw in SEARCH_KEYWORDS)

    check("PROGRESS_FILE 경로", "progress.json" in PROGRESS_FILE)
    check("PHASE1_URLS_FILE 경로", "phase1_urls.json" in PHASE1_URLS_FILE)
    check("PHASE2_BODIES_FILE 경로", "phase2_bodies.jsonl" in PHASE2_BODIES_FILE)

    # ============================================================
    section("7. crawler/utils.py 검증")
    # ============================================================
    from crawler.utils import (
        USER_AGENTS, get_random_ua, polite_delay, get_httpx_headers,
        katec_to_wgs84, address_to_coords, setup_logger, log_error,
        DISTRICT_COORDS,
    )

    check("USER_AGENTS 5개", len(USER_AGENTS) == 5)
    for i, ua in enumerate(USER_AGENTS):
        check(f"UA[{i}] Mobile 포함", "Mobile" in ua)

    ua = get_random_ua()
    check("get_random_ua() 반환", len(ua) > 50)

    headers = get_httpx_headers()
    check("headers User-Agent", "User-Agent" in headers)
    check("headers Accept", "Accept" in headers)
    check("headers Accept-Language", "Accept-Language" in headers)
    check("headers Accept-Encoding", "Accept-Encoding" in headers)
    check("headers ko-KR", "ko-KR" in headers.get("Accept-Language", ""))

    # KATEC 변환 테스트
    lat, lng = katec_to_wgs84(3126564560, 3755628540)
    check("KATEC->WGS84 위도 범위", 33.0 < lat < 43.0, f"lat={lat}")
    check("KATEC->WGS84 경도 범위", 120.0 < lng < 135.0, f"lng={lng}")

    # 주소 -> 좌표
    check("강남구 좌표", address_to_coords("서울 강남구 역삼동") is not None)
    check("송파구 좌표", address_to_coords("서울 송파구 잠실동") is not None)
    check("마포구 좌표", address_to_coords("서울 마포구 합정동") is not None)
    check("수원시 좌표", address_to_coords("경기 수원시 팔달구") is not None)
    check("인천시 좌표", address_to_coords("인천시 남동구") is not None)
    check("없는 주소", address_to_coords("뉴욕 맨해튼") is None)
    check("빈 주소", address_to_coords("") is None)

    check("DISTRICT_COORDS >= 20개", len(DISTRICT_COORDS) >= 20, f"got {len(DISTRICT_COORDS)}")

    # polite_delay 테스트 (실제 대기 없이 함수 존재만 확인)
    import inspect
    check("polite_delay is async", inspect.iscoroutinefunction(polite_delay))
    check("log_error is callable", callable(log_error))
    check("setup_logger is callable", callable(setup_logger))

    # ============================================================
    section("8. crawler/naver_search.py 검증")
    # ============================================================
    with open("crawler/naver_search.py", "r", encoding="utf-8") as f:
        ns_code = f.read()

    check("search_blog async 함수", "async def search_blog" in ns_code)
    check("collect_blog_urls async 함수", "async def collect_blog_urls" in ns_code)
    check("API 엔드포인트 URL", "openapi.naver.com/v1/search/blog.json" in ns_code)
    check("X-Naver-Client-Id 헤더", "X-Naver-Client-Id" in ns_code)
    check("X-Naver-Client-Secret 헤더", "X-Naver-Client-Secret" in ns_code)
    check("display 최대 100 제한", "min(display, 100)" in ns_code)
    check("start 최대 1000 제한", "min(start, 1000)" in ns_code)
    check("HTML 태그 strip", "strip_html" in ns_code or "sub" in ns_code)
    check("URL 중복 제거", "seen_urls" in ns_code)
    check("키워드 간 딜레이", "polite_delay" in ns_code)
    check("연속 실패 처리", "consecutive_fail" in ns_code)
    check("API 키 없을 때 ValueError", "ValueError" in ns_code)
    check("연속 5회 실패 60초 대기", "60" in ns_code)
    check("연속 10회 실패 스킵", "10" in ns_code or "SKIP" in ns_code.upper())

    from crawler.naver_search import search_blog, collect_blog_urls
    check("search_blog import", callable(search_blog))
    check("collect_blog_urls import", callable(collect_blog_urls))

    # API 키 없을 때 ValueError 확인
    try:
        await search_blog("test")
        check("search_blog ValueError (키 없음)", False, "에러 미발생")
    except ValueError as e:
        check("search_blog ValueError (키 없음)", "NAVER_CLIENT" in str(e))
    except Exception as e:
        check("search_blog ValueError (키 없음)", False, f"다른 에러: {type(e).__name__}: {e}")

    # ============================================================
    section("9. crawler/blog_scraper.py 검증")
    # ============================================================
    with open("crawler/blog_scraper.py", "r", encoding="utf-8") as f:
        bs_code = f.read()

    check("scrape_blog_body async 함수", "async def scrape_blog_body" in bs_code)
    check("_convert_to_mobile_url 함수", "def _convert_to_mobile_url" in bs_code)
    check("_extract_body 함수", "def _extract_body" in bs_code)
    check("_clean_text 함수", "def _clean_text" in bs_code)
    check("BODY_SELECTORS 정의", "BODY_SELECTORS" in bs_code)
    check("se-main-container 셀렉터", "se-main-container" in bs_code)
    check("__se_component_area 셀렉터", "__se_component_area" in bs_code)
    check("postViewArea 셀렉터", "postViewArea" in bs_code)
    check("BeautifulSoup 사용", "BeautifulSoup" in bs_code)
    check("lxml 파서", "lxml" in bs_code)
    check("본문 50자 미만 필터", "50" in bs_code)
    check("httpx 사용", "httpx" in bs_code)
    check("Selenium 미사용", "selenium" not in bs_code.lower())

    from crawler.blog_scraper import (
        scrape_blog_body, _convert_to_mobile_url, _extract_body, _clean_text,
        BODY_SELECTORS, DATE_SELECTORS, TITLE_SELECTORS,
    )

    # URL 변환 테스트 (5가지)
    url_tests = [
        ("https://blog.naver.com/user/123", "https://m.blog.naver.com/user/123"),
        ("https://blog.naver.com/PostView.nhn?blogId=user&logNo=123", "https://m.blog.naver.com/user/123"),
        ("https://m.blog.naver.com/user/123", "https://m.blog.naver.com/user/123"),
        ("https://blog.naver.com/PostView.naver?blogId=abc&logNo=456", "https://m.blog.naver.com/abc/456"),
        ("https://example.com/page", "https://example.com/page"),
    ]
    for url, expected in url_tests:
        result = _convert_to_mobile_url(url)
        check(f"URL변환: {url[:50]}", result == expected, f"got {result}")

    # _clean_text 테스트
    check("clean_text HTML제거", "<" not in _clean_text("<b>hello</b> world"))
    check("clean_text 공백정리", "  " not in _clean_text("a  b   c"))

    # 존재하지 않는 URL 크롤링 → None
    result = await scrape_blog_body("https://m.blog.naver.com/nonexistent_user_xyz/99999999999")
    check("존재하지 않는 URL → None", result is None)

    # ============================================================
    section("10. crawler/review_filter.py 검증")
    # ============================================================
    with open("crawler/review_filter.py", "r", encoding="utf-8") as f:
        rf_code = f.read()

    check("FILTER_SYSTEM_PROMPT 정의", "FILTER_SYSTEM_PROMPT" in rf_code)
    check("filter_reviews async 함수", "async def filter_reviews" in rf_code)
    check("_keyword_fallback_filter 함수", "def _keyword_fallback_filter" in rf_code)
    check("extract_pub_name async 함수", "async def extract_pub_name" in rf_code)
    check("LLM 배치 처리", "batch" in rf_code.lower())
    check("야구 키워드 포함", "야구" in rf_code)
    check("중계 키워드 포함", "중계" in rf_code)
    check("KBO 구단명 포함", "트윈스" in rf_code and "베어스" in rf_code)
    check("JSON 파싱", "json.loads" in rf_code)
    check("API 키 체크", "sk-ant-xxxxx" in rf_code)
    check("재시도 로직", "retry" in rf_code.lower() or "attempt" in rf_code.lower())
    check("지수 백오프", "2 **" in rf_code or "2**" in rf_code)
    check("PUB_NAME_SYSTEM_PROMPT", "PUB_NAME_SYSTEM_PROMPT" in rf_code)

    from crawler.review_filter import (
        filter_reviews, _keyword_fallback_filter, extract_pub_name,
        FILTER_SYSTEM_PROMPT, PUB_NAME_SYSTEM_PROMPT,
    )

    # 키워드 폴백 필터 테스트
    test_reviews = [
        {"title": "야구 중계 보면서 맥주 마시기", "body": "스포츠바에서 야구 경기 봤어요 스크린이 크고 좋았습니다"},
        {"title": "맛있는 파스타집", "body": "분위기 좋은 이탈리안 레스토랑 추천합니다"},
        {"title": "LG 트윈스 응원 펍 후기", "body": "KBO 경기를 빔프로젝터로 봤는데 너무 좋았어요 응원 분위기"},
        {"title": "홈런볼 구매 후기", "body": "과자가 맛있어요"},
        {"title": "잠실 스포츠바", "body": "맥주 마시면서 야구 중계 봤어요 TV가 3대 있어요"},
    ]
    filtered = _keyword_fallback_filter(test_reviews)
    check("폴백필터: 야구 관련 3건 통과", len(filtered) == 3, f"got {len(filtered)}")
    check("폴백필터: 파스타집 제외", all("파스타" not in r.get("title", "") for r in filtered))
    check("폴백필터: 홈런볼 제외", all("홈런볼" not in r.get("title", "") for r in filtered))

    # 빈 리스트 테스트
    check("폴백필터: 빈 입력 → 빈 출력", len(_keyword_fallback_filter([])) == 0)

    # filter_reviews with no API key → falls back to keyword filter
    result = await filter_reviews(test_reviews)
    check("filter_reviews 폴백 동작 (API키 없음)", len(result) > 0)
    check("filter_reviews 결과 <= 입력", len(result) <= len(test_reviews))

    # ============================================================
    section("11. crawler/place_resolver.py 검증")
    # ============================================================
    with open("crawler/place_resolver.py", "r", encoding="utf-8") as f:
        pr_code = f.read()

    check("resolve_place async 함수", "async def resolve_place" in pr_code)
    check("search_local async 함수", "async def search_local" in pr_code)
    check("네이버 지역 API URL", "openapi.naver.com/v1/search/local.json" in pr_code)
    check("katec_to_wgs84 사용", "katec_to_wgs84" in pr_code)
    check("address_to_coords 사용", "address_to_coords" in pr_code)
    check("X-Naver-Client-Id", "X-Naver-Client-Id" in pr_code)
    check("API 키 없을 때 ValueError", "ValueError" in pr_code)
    check("area_hint 파라미터", "area_hint" in pr_code)
    check("None 반환 가능", "return None" in pr_code)

    from crawler.place_resolver import resolve_place, search_local

    # API 키 없을 때 에러
    try:
        await search_local("test")
        check("search_local ValueError (키 없음)", False, "에러 미발생")
    except ValueError as e:
        check("search_local ValueError (키 없음)", "NAVER_CLIENT" in str(e))
    except Exception as e:
        check("search_local ValueError (키 없음)", False, f"{type(e).__name__}: {e}")

    # ============================================================
    section("12. crawler/pipeline.py 검증")
    # ============================================================
    with open("crawler/pipeline.py", "r", encoding="utf-8") as f:
        pl_code = f.read()

    check("run_full_pipeline async", "async def run_full_pipeline" in pl_code)
    check("run_phase1 async", "async def run_phase1" in pl_code)
    check("run_phase2 async", "async def run_phase2" in pl_code)
    check("run_phase3 async", "async def run_phase3" in pl_code)
    check("run_phase4 async", "async def run_phase4" in pl_code)
    check("resume_pipeline async", "async def resume_pipeline" in pl_code)
    check("test_single_url async", "async def test_single_url" in pl_code)
    check("show_status 함수", "def show_status" in pl_code)
    check("cluster_reviews_by_pub async", "async def cluster_reviews_by_pub" in pl_code)
    check("is_duplicate 함수", "def is_duplicate" in pl_code)
    check("_load_progress 함수", "def _load_progress" in pl_code)
    check("_save_progress 함수", "def _save_progress" in pl_code)
    check("_append_jsonl 함수", "def _append_jsonl" in pl_code)
    check("_load_jsonl 함수", "def _load_jsonl" in pl_code)
    check("progress.json 사용", "progress.json" in pl_code or "PROGRESS_FILE" in pl_code)
    check("JSONL 형식 사용", "jsonl" in pl_code.lower() or "JSONL" in pl_code or "PHASE2_BODIES_FILE" in pl_code)
    check("중복 검사 로직", "is_duplicate" in pl_code)
    check("spec_extractor 재사용", "extract_pub_spec" in pl_code)
    check("source_evidence 생성", "source_evidence" in pl_code)
    check("uuid 사용 (신규 pub_id)", "uuid" in pl_code)

    from crawler.pipeline import (
        run_full_pipeline, run_phase1_only, run_phase2_only,
        run_phase3_only, run_phase4_only, resume_pipeline,
        test_single_url, show_status, is_duplicate,
        cluster_reviews_by_pub, _normalize_name, _name_similarity,
    )

    # is_duplicate 테스트
    check("동일 매장 판정", is_duplicate(
        "트윈스 베이스캠프", 37.5145, 127.0990,
        "트윈스 베이스캠프", 37.5146, 127.0991,
    ))
    check("공백 제거 동일 판정", is_duplicate(
        "베어스 덕아웃", 37.4990, 127.0485,
        "베어스덕아웃", 37.4991, 127.0486,
    ))
    check("다른 이름 비중복", not is_duplicate(
        "트윈스 베이스캠프", 37.5145, 127.0990,
        "이글스 라운지", 37.5146, 127.0991,
    ))
    check("같은 이름 먼 거리 비중복", not is_duplicate(
        "트윈스 베이스캠프", 37.5145, 127.0990,
        "트윈스 베이스캠프", 37.6000, 127.0990,
    ))
    check("이름 유사+가까운 거리 중복", is_duplicate(
        "스포츠바A", 37.5000, 127.0000,
        "스포츠바A 잠실점", 37.5001, 127.0001,
    ))

    # _normalize_name 테스트
    check("이름 정규화 공백제거", _normalize_name("스포츠 바") == "스포츠바")
    check("이름 정규화 특수문자제거", _normalize_name("스포츠바!@#") == "스포츠바")

    # _name_similarity 테스트
    check("동일 이름 유사도 1.0", _name_similarity("테스트", "테스트") == 1.0)
    check("포함 관계 유사도 >= 0.8", _name_similarity("베어스", "베어스 덕아웃") >= 0.8)
    check("완전 다른 이름 유사도 < 0.8", _name_similarity("트윈스", "이글스") < 0.8)

    # ============================================================
    section("13. scripts/run_crawl.py 검증")
    # ============================================================
    with open("scripts/run_crawl.py", "r", encoding="utf-8") as f:
        rc_code = f.read()

    check("argparse 사용", "argparse" in rc_code)
    check("--full 옵션", "--full" in rc_code)
    check("--phase1 옵션", "--phase1" in rc_code)
    check("--phase2 옵션", "--phase2" in rc_code)
    check("--phase3 옵션", "--phase3" in rc_code)
    check("--resume 옵션", "--resume" in rc_code)
    check("--status 옵션", "--status" in rc_code)
    check("--test-single 옵션", "--test-single" in rc_code)
    check("asyncio.run 사용", "asyncio.run" in rc_code)
    check("dotenv 로드", "load_dotenv" in rc_code)
    check("__main__ 가드", '__name__ == "__main__"' in rc_code)

    # ============================================================
    section("14. main.py /api/stats 엔드포인트 검증")
    # ============================================================
    with open("main.py", "r", encoding="utf-8") as f:
        main_code = f.read()

    check('GET /api/stats 라우트', '/api/stats' in main_code)
    check("total_pubs 반환", "total_pubs" in main_code)
    check("resolved_pubs 반환", "resolved_pubs" in main_code)
    check("fandom_breakdown 반환", "fandom_breakdown" in main_code)
    check("audio_breakdown 반환", "audio_breakdown" in main_code)
    check("avg_review_count 반환", "avg_review_count" in main_code)
    check("last_crawled_at 반환", "last_crawled_at" in main_code)
    check("기존 4개 엔드포인트 유지", all(ep in main_code for ep in [
        '@app.get("/")', '@app.get("/api/pubs")',
        '@app.get("/api/pubs/{pub_id}")', '@app.post("/api/extract-spec")',
    ]))

    # ============================================================
    section("15. API 동작 검증 (서버 연동)")
    # ============================================================
    import httpx
    try:
        async with httpx.AsyncClient(base_url="http://localhost:8000", timeout=10) as c:
            # M1 엔드포인트 호환성
            r = await c.get("/")
            check("GET / 200", r.status_code == 200)

            r = await c.get("/api/pubs")
            check("GET /api/pubs 200", r.status_code == 200)
            pubs = r.json()
            check("펍 3개 반환", len(pubs) == 3, f"got {len(pubs)}")

            r = await c.get("/api/pubs/pub-001")
            check("GET /api/pubs/pub-001 200", r.status_code == 200)

            r = await c.get("/api/pubs", params={"fandom": "LG Twins"})
            check("fandom 필터 동작", len(r.json()) == 1)

            r = await c.get("/api/pubs", params={"audio": "ON"})
            check("audio 필터 동작", len(r.json()) == 2)

            r = await c.post("/api/extract-spec", json={"reviews": ["test"]})
            check("POST /api/extract-spec 200", r.status_code == 200)

            # M2 stats 엔드포인트
            r = await c.get("/api/stats")
            check("GET /api/stats 200", r.status_code == 200, f"status={r.status_code}")
            stats = r.json()
            check("stats.total_pubs", "total_pubs" in stats)
            check("stats.total_pubs == 3", stats.get("total_pubs") == 3, f"got {stats.get('total_pubs')}")
            check("stats.resolved_pubs 존재", "resolved_pubs" in stats)
            check("stats.fandom_breakdown 존재", "fandom_breakdown" in stats)
            check("stats.audio_breakdown 존재", "audio_breakdown" in stats)
            check("stats.avg_review_count 존재", "avg_review_count" in stats)
            check("stats.last_crawled_at 존재", "last_crawled_at" in stats)

            fb = stats.get("fandom_breakdown", {})
            check("fandom LG Twins: 1", fb.get("LG Twins") == 1, f"got {fb.get('LG Twins')}")
            check("fandom Doosan Bears: 1", fb.get("Doosan Bears") == 1)
            check("fandom Hanwha Eagles: 1", fb.get("Hanwha Eagles") == 1)

            ab = stats.get("audio_breakdown", {})
            check("audio ON: 2", ab.get("ON") == 2, f"got {ab.get('ON')}")
            check("audio OFF: 1", ab.get("OFF") == 1)
            check("audio UNKNOWN: 0", ab.get("UNKNOWN") == 0)

    except httpx.ConnectError:
        check("서버 연결", False, "서버가 실행 중이지 않습니다")

    # ============================================================
    section("16. 법적 가드레일 / 금지사항 검증")
    # ============================================================
    all_crawler_code = ""
    for fname in [
        "crawler/config.py", "crawler/utils.py", "crawler/naver_search.py",
        "crawler/blog_scraper.py", "crawler/review_filter.py",
        "crawler/place_resolver.py", "crawler/pipeline.py",
        "scripts/run_crawl.py",
    ]:
        with open(fname, "r", encoding="utf-8") as f:
            all_crawler_code += f.read() + "\n"

    check("Selenium 미사용", "selenium" not in all_crawler_code.lower())
    check("Playwright 미사용", "playwright" not in all_crawler_code.lower())
    check("Puppeteer 미사용", "puppeteer" not in all_crawler_code.lower())
    check("Scrapy 미사용", "scrapy" not in all_crawler_code.lower())
    check("LangChain 미사용", "langchain" not in all_crawler_code.lower())

    # 리뷰 원문 DB 저장 금지 확인
    check("pipeline에 원문 body DB 저장 없음",
          "body" not in [line.strip() for line in all_crawler_code.split("\n")
                         if "session.add" in line or "Column" in line])

    # 블로거 개인정보 DB 저장 금지
    check("bloggername DB 저장 없음", "bloggername" not in pl_code.lower() or "db" not in pl_code.lower())

    # 크롤링 딜레이 2초 미만 금지
    check("CRAWL_DELAY_MIN 기본값 >= 2.0",
          'CRAWL_DELAY_MIN", "2.0"' in open("crawler/config.py", encoding="utf-8").read() or
          "2.0" in open("crawler/config.py", encoding="utf-8").read())

    # 네이버 API 키 하드코딩 금지
    check("네이버 API 키 하드코딩 없음",
          not any(re.search(r"['\"][a-zA-Z0-9]{20,}['\"]", line) and "naver" in line.lower()
                  for line in all_crawler_code.split("\n")))

    # ============================================================
    section("17. 에러 처리 정책 검증")
    # ============================================================
    check("429 Rate Limit 처리", "429" in ns_code)
    check("에러 로그 기록 (log_error)", "log_error" in all_crawler_code)
    check("재시도 로직 (spec_extractor)", "attempt" in rf_code or "retry" in rf_code.lower())
    check("연속 실패 카운터", "consecutive_fail" in all_crawler_code)
    check("progress.json 저장", "save_progress" in pl_code)
    check("개별 건 스킵 (continue/None)", "None" in pl_code or "continue" in pl_code)
    check("errors.log 경로 정의", "errors.log" in all_crawler_code)

    # ============================================================
    section("18. 로깅 체계 검증")
    # ============================================================
    check("JSONL 파일 경로: phase2_bodies.jsonl", "phase2_bodies.jsonl" in all_crawler_code)
    check("JSONL 파일 경로: phase3_filtered.jsonl", "phase3_filtered.jsonl" in all_crawler_code)
    check("JSON 파일 경로: phase1_urls.json", "phase1_urls.json" in all_crawler_code)
    check("JSON 파일 경로: phase3_clusters.json", "phase3_clusters.json" in all_crawler_code)
    check("JSON 파일 경로: progress.json", "progress.json" in all_crawler_code)
    check("errors.log 경로", "errors.log" in all_crawler_code)
    check("실행별 로그 파일 (run_YYYYMMDD)", "run_" in all_crawler_code)

    # ============================================================
    section("19. 중단/재개 기능 검증")
    # ============================================================
    check("progress.json 로드", "_load_progress" in pl_code)
    check("progress.json 저장", "_save_progress" in pl_code)
    check("phase1_completed 플래그", "phase1_completed" in pl_code)
    check("phase2_progress 추적", "phase2_progress" in pl_code)
    check("phase3_completed 플래그", "phase3_completed" in pl_code)
    check("phase4_completed 플래그", "phase4_completed" in pl_code)
    check("scraped_urls 추적 (Phase 2 재개)", "scraped_urls" in pl_code)
    check("resume_pipeline 구현", "async def resume_pipeline" in pl_code)

    # ============================================================
    section("20. Phase간 데이터 흐름 검증")
    # ============================================================
    check("Phase1 → phase1_urls.json 저장", "PHASE1_URLS_FILE" in pl_code)
    check("Phase2 → phase2_bodies.jsonl 저장", "PHASE2_BODIES_FILE" in pl_code)
    check("Phase3 → phase3_filtered.jsonl 저장", "PHASE3_FILTERED_FILE" in pl_code)
    check("Phase3 → phase3_clusters.json 저장", "PHASE3_CLUSTERS_FILE" in pl_code)
    check("Phase4 → DB 저장 (session.add/commit)", "session.add" in pl_code and "session.commit" in pl_code)
    check("Phase 2 재개시 이전 결과 로드", "scraped_urls" in pl_code)
    check("Phase 3 재개시 bodies 로드", "_load_jsonl" in pl_code)

    # ============================================================
    section("21. Milestone 1 완전 호환 검증")
    # ============================================================
    with open("models.py", "r", encoding="utf-8") as f:
        mc = f.read()
    check("Pub 모델 기존 필드 유지: pub_id", "pub_id = Column" in mc)
    check("Pub 모델 기존 필드 유지: name", "name = Column" in mc)
    check("Pub 모델 기존 필드 유지: lat", "lat = Column" in mc)
    check("Pub 모델 기존 필드 유지: lng", "lng = Column" in mc)
    check("Pub 모델 기존 필드 유지: is_claimed", "is_claimed = Column" in mc)
    check("Pub 모델 기존 필드 유지: main_fandom", "main_fandom = Column" in mc)
    check("Pub 모델 기존 필드 유지: screen_quality", "screen_quality = Column" in mc)
    check("Pub 모델 기존 필드 유지: audio_status", "audio_status = Column" in mc)
    check("Pub 모델 기존 필드 유지: reservation_policy", "reservation_policy = Column" in mc)
    check("Pub 모델 기존 필드 유지: ai_summary", "ai_summary = Column" in mc)
    check("Pub 모델 기존 필드 유지: source_evidence", "source_evidence = Column" in mc)
    check("Pub 모델 기존 필드 유지: created_at", "created_at = Column" in mc)
    check("Pub 모델 기존 필드 유지: updated_at", "updated_at = Column" in mc)

    with open("spec_extractor.py", "r", encoding="utf-8") as f:
        se = f.read()
    check("spec_extractor.py 변경 없음 (SYSTEM_PROMPT)", "SYSTEM_PROMPT" in se)
    check("spec_extractor.py extract_pub_spec 유지", "async def extract_pub_spec" in se)

    # ============================================================
    # 최종 결과
    # ============================================================
    print()
    print("=" * 60)
    print(f"  TOTAL: {PASS + FAIL} tests")
    print(f"  PASS:  {PASS}")
    print(f"  FAIL:  {FAIL}")
    print("=" * 60)
    if FAIL > 0:
        print(f"  {FAIL} FAILURES DETECTED")
        sys.exit(1)
    else:
        print("  ALL TESTS PASSED!")


if __name__ == "__main__":
    asyncio.run(main())
