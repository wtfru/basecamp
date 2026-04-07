import os
import time
import hashlib
import logging
from collections import defaultdict
from contextlib import asynccontextmanager
from dotenv import load_dotenv
from fastapi import FastAPI, Depends, Query, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from database import init_db, get_session, async_session
from models import Pub, Report, PageView, ClaimRequest, pub_to_response
from seed_data import seed_database
from spec_extractor import extract_pub_spec

load_dotenv()

ENVIRONMENT = os.getenv("ENVIRONMENT", "development")
ADMIN_TOKEN = os.getenv("ADMIN_TOKEN", "change-me-in-production")

logger = logging.getLogger("basecamp")


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    async with async_session() as session:
        await seed_database(session)
    yield


app = FastAPI(
    title="BaseCamp API",
    description="KBO 스포츠 펍 하이퍼로컬 지도",
    version="0.3.0",
    lifespan=lifespan,
)

if ENVIRONMENT == "production":
    from fastapi.middleware.cors import CORSMiddleware
    cors_origins = os.getenv("CORS_ORIGINS", "").split(",")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins,
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )

rate_limit_store = defaultdict(list)


@app.middleware("http")
async def rate_limit_middleware(request, call_next):
    if request.url.path == "/api/extract-spec":
        client_ip = request.client.host
        now = time.time()
        rate_limit_store[client_ip] = [t for t in rate_limit_store[client_ip] if now - t < 60]
        if len(rate_limit_store[client_ip]) >= 5:
            return JSONResponse(status_code=429, content={"detail": "요청 한도를 초과했습니다."})
        rate_limit_store[client_ip].append(now)
        if len(rate_limit_store) > 10000:
            stale = [ip for ip, ts in rate_limit_store.items() if not ts]
            for ip in stale:
                del rate_limit_store[ip]
    return await call_next(request)


@app.middleware("http")
async def log_requests(request, call_next):
    start = time.time()
    response = await call_next(request)
    duration = time.time() - start
    if duration > 1.0:
        logger.warning(
            f"SLOW REQUEST: {request.method} {request.url.path} "
            f"({duration:.2f}s) status={response.status_code}"
        )
    return response


@app.middleware("http")
async def track_page_views(request, call_next):
    response = await call_next(request)
    path = request.url.path
    if path in ("/", "/health", "/robots.txt") or path.startswith("/static") or path.startswith("/api/admin"):
        return response
    if path.startswith("/pub/") or path.startswith("/api/pubs"):
        try:
            ip_raw = request.client.host if request.client else "unknown"
            ip_hash = hashlib.sha256(ip_raw.encode()).hexdigest()[:16]
            pub_id = None
            if path.startswith("/pub/"):
                pub_id = path.split("/pub/")[-1]
            elif path.startswith("/api/pubs/") and not path.endswith("/search"):
                pub_id = path.split("/api/pubs/")[-1]
            async with async_session() as session:
                pv = PageView(
                    path=path,
                    pub_id=pub_id,
                    referrer=request.headers.get("referer", "")[:1000],
                    user_agent=request.headers.get("user-agent", "")[:500],
                    ip_hash=ip_hash,
                )
                session.add(pv)
                await session.commit()
        except Exception:
            pass
    return response


app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
async def root():
    return FileResponse("static/index.html")


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/pub/{pub_id}")
async def pub_page(pub_id: str):
    return FileResponse("static/index.html")


@app.get("/legal/privacy")
async def privacy_page():
    return FileResponse("static/legal/privacy.html")


@app.get("/legal/terms")
async def terms_page():
    return FileResponse("static/legal/terms.html")


@app.get("/partnership")
async def partnership_page():
    return FileResponse("static/legal/partnership.html")


@app.get("/robots.txt")
async def robots():
    return FileResponse("static/robots.txt")


@app.get("/api/pubs/search")
async def search_pubs(
    q: str = Query(..., min_length=2, description="검색어"),
    session: AsyncSession = Depends(get_session),
):
    query = select(Pub).where(Pub.name.ilike(f"%{q}%")).limit(10)
    result = await session.execute(query)
    pubs = result.scalars().all()
    return [pub_to_response(p) for p in pubs]


@app.get("/api/pubs")
async def get_pubs(
    fandom: str | None = Query(None, description="팀명으로 필터링"),
    audio: str | None = Query(None, description="중계 소리 필터"),
    sw_lat: float | None = Query(None, description="남서 위도"),
    sw_lng: float | None = Query(None, description="남서 경도"),
    ne_lat: float | None = Query(None, description="북동 위도"),
    ne_lng: float | None = Query(None, description="북동 경도"),
    session: AsyncSession = Depends(get_session),
):
    query = select(Pub)
    if fandom:
        query = query.where(Pub.main_fandom == fandom)
    if audio:
        query = query.where(Pub.audio_status == audio.upper())
    if all(v is not None for v in [sw_lat, sw_lng, ne_lat, ne_lng]):
        query = query.where(
            Pub.lat >= sw_lat, Pub.lat <= ne_lat,
            Pub.lng >= sw_lng, Pub.lng <= ne_lng,
        )
    result = await session.execute(query)
    pubs = result.scalars().all()
    return [pub_to_response(p) for p in pubs]


@app.get("/api/pubs/{pub_id}")
async def get_pub(pub_id: str, session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(Pub).where(Pub.pub_id == pub_id))
    pub = result.scalars().first()
    if not pub:
        raise HTTPException(status_code=404, detail="해당 펍을 찾을 수 없습니다.")
    return pub_to_response(pub)


@app.post("/api/extract-spec")
async def extract_spec(payload: dict):
    reviews = payload.get("reviews")
    if not reviews or not isinstance(reviews, list):
        raise HTTPException(status_code=400, detail="reviews 필드는 문자열 리스트여야 합니다.")
    result = await extract_pub_spec(reviews)
    return result


@app.post("/api/reports")
async def create_report(
    payload: dict,
    session: AsyncSession = Depends(get_session),
):
    pub_id = payload.get("pub_id", "")
    message = payload.get("message", "")
    if not pub_id or not message:
        raise HTTPException(status_code=400, detail="pub_id와 message가 필요합니다.")
    report = Report(pub_id=pub_id, message=message)
    session.add(report)
    await session.commit()
    return {"status": "accepted"}


@app.post("/api/claims")
async def create_claim(
    payload: dict,
    session: AsyncSession = Depends(get_session),
):
    pub_id = payload.get("pub_id", "")
    owner_name = payload.get("owner_name", "")
    phone = payload.get("phone", "")
    if not pub_id or not owner_name or not phone:
        raise HTTPException(status_code=400, detail="pub_id, owner_name, phone이 필요합니다.")
    result = await session.execute(select(Pub).where(Pub.pub_id == pub_id))
    if not result.scalars().first():
        raise HTTPException(status_code=404, detail="해당 펍을 찾을 수 없습니다.")
    claim = ClaimRequest(
        pub_id=pub_id,
        owner_name=owner_name,
        phone=phone,
        email=payload.get("email", ""),
        message=payload.get("message", ""),
    )
    session.add(claim)
    await session.commit()
    return {"status": "accepted", "claim_id": claim.claim_id}


@app.get("/api/stats")
async def get_stats(session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(Pub))
    pubs = result.scalars().all()

    total_pubs = len(pubs)
    resolved_pubs = sum(1 for p in pubs if p.is_resolved)

    fandom_breakdown = {}
    audio_breakdown = {"ON": 0, "OFF": 0, "UNKNOWN": 0}
    total_reviews = 0
    last_crawled = None

    for p in pubs:
        fandom = p.main_fandom or "Neutral"
        fandom_breakdown[fandom] = fandom_breakdown.get(fandom, 0) + 1
        audio = p.audio_status or "UNKNOWN"
        audio_breakdown[audio] = audio_breakdown.get(audio, 0) + 1
        total_reviews += p.review_count or 0
        if p.last_crawled_at:
            if last_crawled is None or p.last_crawled_at > last_crawled:
                last_crawled = p.last_crawled_at

    avg_review_count = total_reviews / total_pubs if total_pubs > 0 else 0.0

    return {
        "total_pubs": total_pubs,
        "resolved_pubs": resolved_pubs,
        "fandom_breakdown": fandom_breakdown,
        "audio_breakdown": audio_breakdown,
        "avg_review_count": round(avg_review_count, 1),
        "last_crawled_at": last_crawled.isoformat() if last_crawled else None,
    }


def verify_admin(token: str):
    if token != ADMIN_TOKEN:
        raise HTTPException(status_code=403, detail="Unauthorized")


@app.get("/admin/dashboard")
async def admin_dashboard(token: str = Query(...)):
    verify_admin(token)
    return FileResponse("admin/dashboard.html")


@app.get("/api/admin/reports")
async def admin_reports(
    token: str = Query(...),
    status: str = Query("pending"),
    session: AsyncSession = Depends(get_session),
):
    verify_admin(token)
    result = await session.execute(
        select(Report).where(Report.status == status).order_by(Report.created_at.desc())
    )
    reports = result.scalars().all()
    return [
        {
            "report_id": r.report_id,
            "pub_id": r.pub_id,
            "message": r.message,
            "status": r.status,
            "created_at": r.created_at.isoformat(),
        }
        for r in reports
    ]


@app.patch("/api/admin/reports/{report_id}")
async def update_report(
    report_id: str,
    payload: dict,
    token: str = Query(...),
    session: AsyncSession = Depends(get_session),
):
    verify_admin(token)
    result = await session.execute(
        select(Report).where(Report.report_id == report_id)
    )
    report = result.scalars().first()
    if not report:
        raise HTTPException(status_code=404)
    report.status = payload.get("status", report.status)
    await session.commit()
    return {"status": "updated"}


@app.get("/api/admin/analytics")
async def admin_analytics(
    token: str = Query(...),
    days: int = Query(7),
    session: AsyncSession = Depends(get_session),
):
    verify_admin(token)
    from datetime import datetime, timedelta
    cutoff = datetime.utcnow() - timedelta(days=days)
    result = await session.execute(
        select(PageView).where(PageView.created_at >= cutoff)
    )
    views = result.scalars().all()
    total_views = len(views)
    unique_visitors = len(set(v.ip_hash for v in views if v.ip_hash))
    pub_views = {}
    for v in views:
        if v.pub_id:
            pub_views[v.pub_id] = pub_views.get(v.pub_id, 0) + 1
    top_pubs = sorted(pub_views.items(), key=lambda x: x[1], reverse=True)[:10]
    daily = {}
    for v in views:
        day = v.created_at.strftime("%Y-%m-%d") if v.created_at else "unknown"
        daily[day] = daily.get(day, 0) + 1
    return {
        "period_days": days,
        "total_views": total_views,
        "unique_visitors": unique_visitors,
        "top_pubs": [{"pub_id": pid, "views": cnt} for pid, cnt in top_pubs],
        "daily": daily,
    }


@app.get("/api/admin/claims")
async def admin_claims(
    token: str = Query(...),
    status: str = Query("pending"),
    session: AsyncSession = Depends(get_session),
):
    verify_admin(token)
    result = await session.execute(
        select(ClaimRequest).where(ClaimRequest.status == status).order_by(ClaimRequest.created_at.desc())
    )
    claims = result.scalars().all()
    return [
        {
            "claim_id": c.claim_id,
            "pub_id": c.pub_id,
            "owner_name": c.owner_name,
            "phone": c.phone,
            "email": c.email,
            "message": c.message,
            "status": c.status,
            "created_at": c.created_at.isoformat(),
        }
        for c in claims
    ]


@app.get("/api/admin/crawl-log")
async def admin_crawl_log(token: str = Query(...)):
    verify_admin(token)
    log_path = "data/crawl_log/scheduled.log"
    if not os.path.exists(log_path):
        return {"lines": []}
    with open(log_path, "r", encoding="utf-8") as f:
        lines = f.readlines()
    return {"lines": [l.strip() for l in lines[-20:]]}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=os.getenv("APP_HOST", "0.0.0.0"),
        port=int(os.getenv("APP_PORT", "8000")),
        reload=True,
    )
