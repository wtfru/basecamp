import json
from models import Pub

SEED_PUBS = [
    Pub(
        pub_id="pub-001",
        name="트윈스 베이스캠프",
        lat=37.5145,
        lng=127.0990,
        is_claimed=False,
        main_fandom="LG Twins",
        screen_quality="120인치 빔프로젝터 1대 + 55인치 TV 3대",
        audio_status="ON",
        reservation_policy="경기일 예약 불가, 선착순 입장",
        ai_summary="잠실 직관 후 2차로 몰려드는 LG 팬들의 아지트. 유니폼 착용 손님이 대다수이며, 득점 시 매장 전체가 떼창 분위기. 안주보다 맥주 회전이 빠른 전형적 스포츠 펍.",
        source_evidence=json.dumps(["블로그 리뷰(24.04)", "블로그 리뷰(24.07)", "영수증 리뷰(24.09)"], ensure_ascii=False),
        crawl_version=0,
    ),
    Pub(
        pub_id="pub-002",
        name="베어스 덕아웃",
        lat=37.4990,
        lng=127.0485,
        is_claimed=False,
        main_fandom="Doosan Bears",
        screen_quality="80인치 TV 2대 (벽걸이)",
        audio_status="ON",
        reservation_policy="네이버 예약 가능 (경기일 2일 전 오픈)",
        ai_summary="강남역 인근 두산 팬 밀집 지역. 조용히 집중해서 경기를 보는 분위기. 사장님이 두산 팬이라 비시즌에도 하이라이트를 틀어줌. 안주 퀄리티가 좋다는 리뷰 다수.",
        source_evidence=json.dumps(["블로그 리뷰(24.05)", "블로그 리뷰(24.08)"], ensure_ascii=False),
        crawl_version=0,
    ),
    Pub(
        pub_id="pub-003",
        name="이글스 라운지",
        lat=37.4775,
        lng=126.9820,
        is_claimed=False,
        main_fandom="Hanwha Eagles",
        screen_quality="100인치 빔프로젝터 1대 + 43인치 TV 2대",
        audio_status="OFF",
        reservation_policy="전화 예약만 가능",
        ai_summary="한화 팬들이 서울에서 모이는 몇 안 되는 거점. 경기일에는 주황색 물결. 빔프로젝터 화질은 좋으나 중계 소리 대신 매장 음악이 나오는 점이 아쉽다는 리뷰 존재.",
        source_evidence=json.dumps(["블로그 리뷰(24.06)", "영수증 리뷰(24.10)"], ensure_ascii=False),
        crawl_version=0,
    ),
]


async def seed_database(session):
    from sqlalchemy import select
    result = await session.execute(select(Pub).limit(1))
    if result.scalars().first() is None:
        session.add_all(SEED_PUBS)
        await session.commit()
