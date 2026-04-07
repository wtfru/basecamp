import os
import json
import asyncio
from datetime import datetime
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from crawler.config import (
    SEARCH_KEYWORDS, CRAWL_DELAY_MIN, CRAWL_DELAY_MAX,
    ANTHROPIC_API_KEY, LLM_MODEL,
    PROGRESS_FILE, PHASE1_URLS_FILE, PHASE2_BODIES_FILE,
    PHASE3_FILTERED_FILE, PHASE3_CLUSTERS_FILE,
)
from crawler.utils import polite_delay, log_error, setup_logger
from crawler.naver_search import collect_blog_urls
from crawler.blog_scraper import scrape_blog_body
from crawler.review_filter import filter_reviews, extract_pub_name, _fallback_extract_pub_name
from crawler.place_resolver import resolve_place

logger = setup_logger()


def _load_progress() -> dict:
    if os.path.exists(PROGRESS_FILE):
        with open(PROGRESS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def _save_progress(progress: dict):
    os.makedirs(os.path.dirname(PROGRESS_FILE), exist_ok=True)
    with open(PROGRESS_FILE, "w", encoding="utf-8") as f:
        json.dump(progress, f, ensure_ascii=False, indent=2)


def _append_jsonl(filepath: str, record: dict):
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with open(filepath, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def _load_jsonl(filepath: str) -> list[dict]:
    if not os.path.exists(filepath):
        return []
    results = []
    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    results.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    return results


def _normalize_name(name: str) -> str:
    import re
    name = re.sub(r"[^\w가-힣a-zA-Z0-9]", "", name)
    return name.lower().strip()


def _name_similarity(a: str, b: str) -> float:
    a_norm = _normalize_name(a)
    b_norm = _normalize_name(b)
    if not a_norm or not b_norm:
        return 0.0
    if a_norm == b_norm:
        return 1.0
    if a_norm in b_norm or b_norm in a_norm:
        return 0.85
    common = sum(1 for c in a_norm if c in b_norm)
    return common / max(len(a_norm), len(b_norm))


def is_duplicate(existing_name: str, existing_lat: float, existing_lng: float,
                 new_name: str, new_lat: float, new_lng: float) -> bool:
    similarity = _name_similarity(existing_name, new_name)
    lat_close = abs(existing_lat - new_lat) < 0.0009
    lng_close = abs(existing_lng - new_lng) < 0.0011
    return similarity >= 0.8 and lat_close and lng_close


async def run_phase1() -> list[dict]:
    logger.info("=" * 60)
    logger.info("[Phase 1] 네이버 블로그 검색 시작")
    logger.info(f"  키워드 수: {len(SEARCH_KEYWORDS)}")
    logger.info("=" * 60)

    urls = await collect_blog_urls(SEARCH_KEYWORDS)

    os.makedirs(os.path.dirname(PHASE1_URLS_FILE), exist_ok=True)
    with open(PHASE1_URLS_FILE, "w", encoding="utf-8") as f:
        json.dump(urls, f, ensure_ascii=False, indent=2)

    progress = _load_progress()
    progress["phase1_completed"] = True
    progress["phase1_result"] = {
        "total_urls": len(urls),
        "unique_urls": len(urls),
    }
    progress["started_at"] = progress.get("started_at", datetime.now().isoformat())
    _save_progress(progress)

    logger.info(f"[Phase 1] 완료: {len(urls)}개 URL → {PHASE1_URLS_FILE}")
    return urls


async def run_phase2(urls: list[dict] = None) -> list[dict]:
    if urls is None:
        if not os.path.exists(PHASE1_URLS_FILE):
            logger.error("[Phase 2] Phase 1 결과 파일이 없습니다. Phase 1을 먼저 실행하세요.")
            return []
        with open(PHASE1_URLS_FILE, "r", encoding="utf-8") as f:
            urls = json.load(f)

    progress = _load_progress()
    scraped_urls = set(progress.get("phase2_progress", {}).get("scraped_urls", []))
    already_scraped = _load_jsonl(PHASE2_BODIES_FILE)

    remaining = [u for u in urls if u["url"] not in scraped_urls]

    logger.info("=" * 60)
    logger.info(f"[Phase 2] 블로그 본문 크롤링 시작")
    logger.info(f"  전체: {len(urls)}, 완료: {len(scraped_urls)}, 남은: {len(remaining)}")
    logger.info("=" * 60)

    completed = len(scraped_urls)
    failed = progress.get("phase2_progress", {}).get("failed", 0)
    consecutive_fails = 0
    bodies = already_scraped[:]

    for i, url_info in enumerate(remaining):
        url = url_info["url"]
        logger.info(f"[Phase 2] {completed + i + 1}/{len(urls)}: {url[:80]}...")

        result = await scrape_blog_body(url)
        scraped_urls.add(url)

        if result:
            result["scraped_at"] = datetime.now().isoformat()
            result["keyword"] = url_info.get("keyword", "")
            _append_jsonl(PHASE2_BODIES_FILE, result)
            bodies.append(result)
            consecutive_fails = 0
        else:
            failed += 1
            consecutive_fails += 1

            if consecutive_fails >= 10:
                logger.warning("[Phase 2] 연속 10회 실패 - 60초 대기")
                await asyncio.sleep(60)
                consecutive_fails = 0
            elif consecutive_fails >= 5:
                logger.warning("[Phase 2] 연속 5회 실패 - 60초 대기")
                await asyncio.sleep(60)

        if (completed + i + 1) % 50 == 0:
            progress["phase"] = "phase2"
            progress["phase2_progress"] = {
                "total": len(urls),
                "completed": completed + i + 1,
                "failed": failed,
                "scraped_urls": list(scraped_urls),
            }
            _save_progress(progress)

        await polite_delay(CRAWL_DELAY_MIN, CRAWL_DELAY_MAX)

    progress["phase"] = "phase2"
    progress["phase2_progress"] = {
        "total": len(urls),
        "completed": len(urls),
        "failed": failed,
        "scraped_urls": list(scraped_urls),
    }
    _save_progress(progress)

    body_count = len(bodies)
    logger.info(f"[Phase 2] 완료: {body_count}건 본문 확보 (실패: {failed}건)")
    return bodies


async def run_phase3(bodies: list[dict] = None) -> dict[str, list[dict]]:
    if bodies is None:
        bodies = _load_jsonl(PHASE2_BODIES_FILE)

    if not bodies:
        logger.error("[Phase 3] 크롤링된 본문이 없습니다.")
        return {}

    logger.info("=" * 60)
    logger.info(f"[Phase 3-1] LLM 필터링 시작 ({len(bodies)}건)")
    logger.info("=" * 60)

    filtered = await filter_reviews(bodies)

    if os.path.exists(PHASE3_FILTERED_FILE):
        os.remove(PHASE3_FILTERED_FILE)
    for review in filtered:
        _append_jsonl(PHASE3_FILTERED_FILE, review)

    logger.info(f"[Phase 3-1] 필터 완료: {len(bodies)} → {len(filtered)}")

    logger.info("=" * 60)
    logger.info(f"[Phase 3-2] 매장 클러스터링 시작 ({len(filtered)}건)")
    logger.info("=" * 60)

    clusters = await cluster_reviews_by_pub(filtered)

    os.makedirs(os.path.dirname(PHASE3_CLUSTERS_FILE), exist_ok=True)
    serializable_clusters = {}
    for name, reviews in clusters.items():
        serializable_clusters[name] = [
            {"url": r.get("url", ""), "title": r.get("title", ""), "date": r.get("date", "")}
            for r in reviews
        ]
    with open(PHASE3_CLUSTERS_FILE, "w", encoding="utf-8") as f:
        json.dump(serializable_clusters, f, ensure_ascii=False, indent=2)

    progress = _load_progress()
    progress["phase3_completed"] = True
    _save_progress(progress)

    logger.info(f"[Phase 3-2] 클러스터링 완료: {len(clusters)}개 매장")
    return clusters


async def cluster_reviews_by_pub(filtered_reviews: list[dict]) -> dict[str, list[dict]]:
    api_key = ANTHROPIC_API_KEY
    use_llm = api_key and not api_key.startswith("sk-ant-xxxxx")

    client = None
    if use_llm:
        from anthropic import AsyncAnthropic
        client = AsyncAnthropic(api_key=api_key)

    clusters: dict[str, list[dict]] = {}
    name_map: dict[str, str] = {}

    for i, review in enumerate(filtered_reviews):
        if use_llm and client:
            pub_name = await extract_pub_name(review.get("body", ""), client)
        else:
            pub_name = _fallback_extract_pub_name(review)

        if pub_name == "UNKNOWN" or not pub_name:
            pub_name = f"미확인매장_{i+1}"

        normalized = _normalize_name(pub_name)
        matched_key = None
        for existing_norm, existing_orig in name_map.items():
            if _name_similarity(normalized, existing_norm) >= 0.8:
                matched_key = existing_orig
                break

        if matched_key:
            clusters[matched_key].append(review)
        else:
            name_map[normalized] = pub_name
            clusters[pub_name] = [review]

        if (i + 1) % 20 == 0:
            logger.info(f"  클러스터링 진행: {i+1}/{len(filtered_reviews)} ({len(clusters)}개 매장)")

    return clusters


async def run_phase4(clusters: dict[str, list[dict]] = None):
    if clusters is None:
        if not os.path.exists(PHASE3_CLUSTERS_FILE):
            logger.error("[Phase 4] Phase 3 결과 파일이 없습니다.")
            return
        with open(PHASE3_CLUSTERS_FILE, "r", encoding="utf-8") as f:
            cluster_meta = json.load(f)
        filtered_bodies = _load_jsonl(PHASE3_FILTERED_FILE)
        body_by_url = {b["url"]: b for b in filtered_bodies}
        clusters = {}
        for name, review_metas in cluster_meta.items():
            clusters[name] = []
            for meta in review_metas:
                full = body_by_url.get(meta.get("url", ""))
                if full:
                    clusters[name].append(full)

    import sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from database import async_session, init_db
    from models import Pub
    from spec_extractor import extract_pub_spec

    await init_db()

    logger.info("=" * 60)
    logger.info(f"[Phase 4] DB 적재 시작 ({len(clusters)}개 매장)")
    logger.info("=" * 60)

    saved = 0
    updated = 0

    for pub_name, reviews in clusters.items():
        if pub_name.startswith("미확인매장_"):
            continue

        logger.info(f"[Phase 4] 매장: '{pub_name}' ({len(reviews)}개 리뷰)")

        review_texts = [r.get("body", "") for r in reviews if r.get("body")]
        if not review_texts:
            continue

        spec = await extract_pub_spec(review_texts)

        location = await resolve_place(pub_name)
        await polite_delay(CRAWL_DELAY_MIN, CRAWL_DELAY_MAX)

        lat = location["lat"] if location else 0.0
        lng = location["lng"] if location else 0.0
        address = location.get("road_address", "") if location else ""
        is_resolved = lat != 0.0 and lng != 0.0

        source_evidence = []
        for r in reviews:
            postdate = r.get("date", "") or r.get("postdate", "")
            if postdate and len(postdate) >= 7:
                yy = postdate[2:4] if len(postdate) >= 4 else "??"
                mm = postdate[5:7] if len(postdate) >= 7 else postdate[4:6] if len(postdate) >= 6 else "??"
                source_evidence.append(f"블로그 리뷰({yy}.{mm})")
            else:
                source_evidence.append("블로그 리뷰(날짜 미상)")

        async with async_session() as session:
            result = await session.execute(select(Pub))
            existing_pubs = result.scalars().all()

            dup_pub = None
            for ep in existing_pubs:
                if is_duplicate(ep.name, ep.lat, ep.lng, pub_name, lat, lng):
                    dup_pub = ep
                    break

            if dup_pub:
                dup_pub.ai_summary = spec.get("ai_summary", dup_pub.ai_summary)
                dup_pub.main_fandom = spec.get("main_fandom", dup_pub.main_fandom)
                dup_pub.screen_quality = spec.get("screen_quality", dup_pub.screen_quality)
                dup_pub.audio_status = spec.get("audio_status", dup_pub.audio_status)
                dup_pub.reservation_policy = spec.get("reservation_policy", dup_pub.reservation_policy)
                old_evidence = json.loads(dup_pub.source_evidence or "[]")
                dup_pub.source_evidence = json.dumps(
                    list(set(old_evidence + source_evidence)), ensure_ascii=False
                )
                dup_pub.review_count = (dup_pub.review_count or 0) + len(reviews)
                dup_pub.last_crawled_at = datetime.now()
                dup_pub.crawl_version = (dup_pub.crawl_version or 0) + 1
                if is_resolved and not dup_pub.is_resolved:
                    dup_pub.lat = lat
                    dup_pub.lng = lng
                    dup_pub.is_resolved = True
                await session.commit()
                updated += 1
                logger.info(f"  → 기존 매장 업데이트: '{dup_pub.name}'")
            else:
                import uuid
                new_pub = Pub(
                    pub_id=str(uuid.uuid4()),
                    name=location["name"] if location else pub_name,
                    lat=lat,
                    lng=lng,
                    is_claimed=False,
                    main_fandom=spec.get("main_fandom", "Neutral"),
                    screen_quality=spec.get("screen_quality", "정보 없음"),
                    audio_status=spec.get("audio_status", "UNKNOWN"),
                    reservation_policy=spec.get("reservation_policy", "정보 없음"),
                    ai_summary=spec.get("ai_summary", ""),
                    source_evidence=json.dumps(source_evidence, ensure_ascii=False),
                    is_resolved=is_resolved,
                    review_count=len(reviews),
                    last_crawled_at=datetime.now(),
                    crawl_version=1,
                )
                session.add(new_pub)
                await session.commit()
                saved += 1
                logger.info(f"  → 신규 매장 저장: '{new_pub.name}' (좌표: {lat}, {lng})")

    progress = _load_progress()
    progress["phase4_completed"] = True
    _save_progress(progress)

    logger.info(f"[Phase 4] 완료: 신규 {saved}건, 업데이트 {updated}건")


async def run_full_pipeline():
    progress = _load_progress()
    progress["started_at"] = datetime.now().isoformat()
    progress["phase"] = "phase1"
    _save_progress(progress)

    logger.info("=" * 60)
    logger.info("  BaseCamp 크롤링 파이프라인 시작")
    logger.info("=" * 60)

    urls = await run_phase1()
    bodies = await run_phase2(urls)
    clusters = await run_phase3(bodies)
    await run_phase4(clusters)

    logger.info("=" * 60)
    logger.info("  전체 파이프라인 완료!")
    logger.info("=" * 60)


async def run_phase1_only():
    await run_phase1()


async def run_phase2_only(urls_json_path: str = None):
    urls = None
    if urls_json_path:
        with open(urls_json_path, "r", encoding="utf-8") as f:
            urls = json.load(f)
    await run_phase2(urls)


async def run_phase3_only():
    await run_phase3()


async def run_phase4_only():
    await run_phase4()


async def resume_pipeline():
    progress = _load_progress()
    if not progress:
        logger.info("진행 상황 없음. 전체 파이프라인을 처음부터 시작합니다.")
        await run_full_pipeline()
        return

    logger.info(f"[Resume] 진행 상황 로드: phase={progress.get('phase', 'unknown')}")

    if not progress.get("phase1_completed"):
        await run_full_pipeline()
        return

    if progress.get("phase2_progress", {}).get("completed", 0) < progress.get("phase2_progress", {}).get("total", 0):
        logger.info("[Resume] Phase 2 재개")
        bodies = await run_phase2()
        clusters = await run_phase3(bodies)
        await run_phase4(clusters)
        return

    if not progress.get("phase3_completed"):
        logger.info("[Resume] Phase 3부터 시작")
        clusters = await run_phase3()
        await run_phase4(clusters)
        return

    if not progress.get("phase4_completed"):
        logger.info("[Resume] Phase 4부터 시작")
        await run_phase4()
        return

    logger.info("[Resume] 이미 전체 파이프라인이 완료되었습니다.")


async def test_single_url(url: str):
    logger.info(f"[Test] 단일 URL 테스트: {url}")

    logger.info("[Test] Phase 2: 본문 크롤링...")
    result = await scrape_blog_body(url)
    if not result:
        logger.error("[Test] 본문 크롤링 실패")
        return

    logger.info(f"[Test] 제목: {result['title']}")
    logger.info(f"[Test] 본문 길이: {len(result['body'])}자")
    logger.info(f"[Test] 날짜: {result['date']}")

    logger.info("[Test] Phase 3: LLM 스펙 추출...")
    import sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from spec_extractor import extract_pub_spec

    spec = await extract_pub_spec([result["body"]])
    logger.info("[Test] 추출 결과:")
    print(json.dumps(spec, ensure_ascii=False, indent=2))


def show_status():
    progress = _load_progress()
    if not progress:
        print("진행 상황 없음. 파이프라인이 아직 실행되지 않았습니다.")
        return

    print("=" * 50)
    print("  BaseCamp 크롤링 파이프라인 상태")
    print("=" * 50)
    print(f"  시작 시간: {progress.get('started_at', '미정')}")
    print(f"  현재 Phase: {progress.get('phase', '미정')}")
    print()

    if progress.get("phase1_completed"):
        p1 = progress.get("phase1_result", {})
        print(f"  [Phase 1] 완료 - URL {p1.get('unique_urls', 0)}개 수집")
    else:
        print("  [Phase 1] 미완료")

    p2 = progress.get("phase2_progress", {})
    if p2:
        print(f"  [Phase 2] {p2.get('completed', 0)}/{p2.get('total', 0)} (실패: {p2.get('failed', 0)})")
    else:
        print("  [Phase 2] 미시작")

    print(f"  [Phase 3] {'완료' if progress.get('phase3_completed') else '미완료'}")
    print(f"  [Phase 4] {'완료' if progress.get('phase4_completed') else '미완료'}")
    print("=" * 50)
