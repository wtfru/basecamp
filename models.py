import uuid
import json
from datetime import datetime
from sqlalchemy import Column, String, Float, Boolean, DateTime, Text, Integer
from sqlalchemy.orm import DeclarativeBase
from pydantic import BaseModel


class Base(DeclarativeBase):
    pass


class Pub(Base):
    __tablename__ = "pubs"

    pub_id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(200), nullable=False)
    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)
    is_claimed = Column(Boolean, default=False)

    main_fandom = Column(String(50), default="Neutral")
    screen_quality = Column(String(300), default="정보 없음")
    audio_status = Column(String(10), default="UNKNOWN")
    reservation_policy = Column(String(200), default="정보 없음")

    ai_summary = Column(Text, default="")

    source_evidence = Column(Text, default="[]")

    is_resolved = Column(Boolean, default=False)
    review_count = Column(Integer, default=0)
    last_crawled_at = Column(DateTime, nullable=True)
    crawl_version = Column(Integer, default=1)

    is_active = Column(Boolean, default=True)
    inactive_count = Column(Integer, default=0)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Report(Base):
    __tablename__ = "reports"

    report_id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    pub_id = Column(String, nullable=False)
    message = Column(Text, nullable=False)
    status = Column(String(20), default="pending")
    created_at = Column(DateTime, default=datetime.utcnow)


class PageView(Base):
    __tablename__ = "page_views"

    id = Column(Integer, primary_key=True, autoincrement=True)
    path = Column(String(500), nullable=False)
    pub_id = Column(String, nullable=True)
    referrer = Column(String(1000), nullable=True)
    user_agent = Column(String(500), nullable=True)
    ip_hash = Column(String(64), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class ClaimRequest(Base):
    __tablename__ = "claim_requests"

    claim_id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    pub_id = Column(String, nullable=False)
    owner_name = Column(String(100), nullable=False)
    phone = Column(String(20), nullable=False)
    email = Column(String(200), nullable=True)
    message = Column(Text, nullable=True)
    status = Column(String(20), default="pending")
    created_at = Column(DateTime, default=datetime.utcnow)


class LocationSchema(BaseModel):
    lat: float
    lng: float


class StaticSpecSchema(BaseModel):
    main_fandom: str
    screen_quality: str
    audio_status: str
    reservation_policy: str


class PubResponse(BaseModel):
    pub_id: str
    name: str
    location: LocationSchema
    is_claimed: bool
    static_spec: StaticSpecSchema
    ai_summary: str
    source_evidence: list[str]

    class Config:
        from_attributes = True


class SpecExtractorResponse(BaseModel):
    main_fandom: str
    screen_quality: str
    audio_status: str
    reservation_policy: str
    ai_summary: str
    source_evidence: list[str]


def pub_to_response(pub: Pub) -> dict:
    return PubResponse(
        pub_id=pub.pub_id,
        name=pub.name,
        location=LocationSchema(lat=pub.lat, lng=pub.lng),
        is_claimed=pub.is_claimed,
        static_spec=StaticSpecSchema(
            main_fandom=pub.main_fandom,
            screen_quality=pub.screen_quality,
            audio_status=pub.audio_status,
            reservation_policy=pub.reservation_policy,
        ),
        ai_summary=pub.ai_summary,
        source_evidence=json.loads(pub.source_evidence),
    ).model_dump()
