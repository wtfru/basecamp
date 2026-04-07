import asyncio, json, sys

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

async def main():
    import httpx
    async with httpx.AsyncClient(base_url="http://localhost:8000", timeout=10) as c:

        print("=== 1. 서버 기동 테스트 ===")
        try:
            r = await c.get("/")
            check("서버 응답", r.status_code == 200, f"status={r.status_code}")
        except Exception as e:
            check("서버 응답", False, str(e))
            return

        print()
        print("=== 2. 메인 페이지 (다크 테마 지도) ===")
        r = await c.get("/")
        html = r.text
        check("HTML 반환", "DOCTYPE html" in html)
        check("Leaflet CSS 로드", "leaflet@1.9.4/dist/leaflet.css" in html)
        check("Leaflet JS 로드", "leaflet@1.9.4/dist/leaflet.js" in html)
        check("style.css 로드", "/static/css/style.css" in html)
        check("app.js 로드", "/static/js/app.js" in html)
        check("지도 div 존재", 'id="map"' in html)

        print()
        print("=== 3. CSS 검증 (다크 테마) ===")
        r = await c.get("/static/css/style.css")
        css = r.text
        check("CSS 로드", r.status_code == 200)
        check("다크 배경색", "--bg-primary: #0F1923" in css)
        check("헤더 높이", "--header-height: 56px" in css)
        check("바텀시트 z-index", "--z-sheet: 1100" in css)
        check("오디오 ON 색상", "--audio-on: #00C853" in css)
        check("오디오 OFF 색상", "--audio-off: #FF5252" in css)
        check("오디오 UNKNOWN 색상", "--audio-unknown: #FFD600" in css)
        check("바텀시트 border-radius", "border-radius: 16px 16px 0 0" in css)
        check("sheet-handle 40px", "width: 40px" in css)
        check("sheet-handle 4px", "height: 4px" in css)
        check("backdrop-filter", "backdrop-filter: blur(10px)" in css)
        check("팬덤 뱃지 스타일", ".fandom-badge" in css)
        check("audio-dot 스타일", ".audio-dot" in css)
        check("source-tag 스타일", ".source-tag" in css)
        check("body overflow hidden", "overflow: hidden" in css)
        check("map position absolute", "#map" in css)
        check("filter-panel transform", "translateY(-100%)" in css)
        check("bottom-sheet transform", "translateY(100%)" in css)
        check("헤더 backdrop-filter", "rgba(15, 25, 35, 0.85)" in css or "rgba(15,25,35,0.85)" in css)

        print()
        print("=== 4. JS 검증 ===")
        r = await c.get("/static/js/app.js")
        js = r.text
        check("JS 로드", r.status_code == 200)
        check("KBO_TEAMS 정의", "const KBO_TEAMS" in js)
        teams = ["LG Twins", "Doosan Bears", "KT Wiz", "SSG Landers", "NC Dinos",
                 "Kiwoom Heroes", "Samsung Lions", "Lotte Giants", "Hanwha Eagles", "KIA Tigers"]
        for t in teams:
            check(f"구단 {t} 포함", t in js)
        check("LG Twins primary=#C30452", "#C30452" in js)
        check("Doosan Bears primary=#131230", "#131230" in js)
        check("Hanwha Eagles primary=#F37321", "#F37321" in js)
        check("KIA Tigers primary=#EA0029", "#EA0029" in js)
        check("Neutral 색상 #6B7280", "#6B7280" in js)
        check("CircleMarker 사용", "circleMarker" in js)
        check("radius: 10", "radius: 10" in js)
        check("fillOpacity: 0.9", "fillOpacity: 0.9" in js)
        check("stroke color #FFFFFF", '"#FFFFFF"' in js)
        check("weight: 2", "weight: 2" in js)
        check("서울시청 중심 lat", "37.5665" in js)
        check("서울시청 중심 lng", "126.9780" in js)
        check("줌 레벨 12", "zoom: 12" in js)
        check("CartoDB Dark 타일", "dark_all" in js)
        check("zoomControl false", "zoomControl: false" in js)
        check("줌 bottomright", "bottomright" in js)
        check("fetchPubs 함수", "async function fetchPubs" in js)
        check("showPubDetail 함수", "function showPubDetail" in js)
        check("applyFilters 함수", "function applyFilters" in js)
        check("필터 토글 이벤트", "filter-toggle" in js)
        check("필터 초기화 이벤트", "filter-reset" in js)
        check("지도 클릭 바텀시트 닫기", 'map.on("click"' in js)
        check("DOMContentLoaded", "DOMContentLoaded" in js)
        check("Neutral 드롭다운 제외", 'key === "Neutral"' in js)
        check("한글 팀명 LG 트윈스", "LG 트윈스" in js)
        check("한글 팀명 두산 베어스", "두산 베어스" in js)

        print()
        print("=== 5. GET /api/pubs -- 전체 목록 ===")
        r = await c.get("/api/pubs")
        check("상태코드 200", r.status_code == 200)
        pubs = r.json()
        check("3개 펍 반환", len(pubs) == 3, f"got {len(pubs)}")

        pub1 = pubs[0]
        check("pub_id 필드", "pub_id" in pub1)
        check("name 필드", "name" in pub1)
        check("location 필드", "location" in pub1)
        check("location.lat", "lat" in pub1["location"])
        check("location.lng", "lng" in pub1["location"])
        check("is_claimed 필드", "is_claimed" in pub1)
        check("static_spec 필드", "static_spec" in pub1)
        check("static_spec.main_fandom", "main_fandom" in pub1["static_spec"])
        check("static_spec.screen_quality", "screen_quality" in pub1["static_spec"])
        check("static_spec.audio_status", "audio_status" in pub1["static_spec"])
        check("static_spec.reservation_policy", "reservation_policy" in pub1["static_spec"])
        check("ai_summary 필드", "ai_summary" in pub1)
        check("source_evidence (list)", isinstance(pub1.get("source_evidence"), list))

        print()
        print("=== 6. 시드 데이터 검증 ===")
        pubs_by_id = {p["pub_id"]: p for p in pubs}

        p1 = pubs_by_id.get("pub-001")
        check("pub-001 존재", p1 is not None)
        if p1:
            check("pub-001 name=트윈스 베이스캠프", p1["name"] == "트윈스 베이스캠프", p1["name"])
            check("pub-001 fandom=LG Twins", p1["static_spec"]["main_fandom"] == "LG Twins")
            check("pub-001 audio=ON", p1["static_spec"]["audio_status"] == "ON")
            check("pub-001 lat=37.5145", p1["location"]["lat"] == 37.5145)
            check("pub-001 lng=127.099", p1["location"]["lng"] == 127.099)
            check("pub-001 is_claimed=false", p1["is_claimed"] is False)
            check("pub-001 source_evidence 3개", len(p1["source_evidence"]) == 3, f"got {len(p1['source_evidence'])}")

        p2 = pubs_by_id.get("pub-002")
        check("pub-002 존재", p2 is not None)
        if p2:
            check("pub-002 name=베어스 덕아웃", p2["name"] == "베어스 덕아웃", p2["name"])
            check("pub-002 fandom=Doosan Bears", p2["static_spec"]["main_fandom"] == "Doosan Bears")
            check("pub-002 audio=ON", p2["static_spec"]["audio_status"] == "ON")
            check("pub-002 source_evidence 2개", len(p2["source_evidence"]) == 2)

        p3 = pubs_by_id.get("pub-003")
        check("pub-003 존재", p3 is not None)
        if p3:
            check("pub-003 name=이글스 라운지", p3["name"] == "이글스 라운지", p3["name"])
            check("pub-003 fandom=Hanwha Eagles", p3["static_spec"]["main_fandom"] == "Hanwha Eagles")
            check("pub-003 audio=OFF", p3["static_spec"]["audio_status"] == "OFF")
            check("pub-003 source_evidence 2개", len(p3["source_evidence"]) == 2)

        print()
        print("=== 7. GET /api/pubs?fandom= 필터 ===")
        r = await c.get("/api/pubs", params={"fandom": "LG Twins"})
        check("fandom=LG Twins -> 1개", len(r.json()) == 1, f"got {len(r.json())}")
        check("올바른 팀 반환", r.json()[0]["static_spec"]["main_fandom"] == "LG Twins")

        r = await c.get("/api/pubs", params={"fandom": "Doosan Bears"})
        check("fandom=Doosan Bears -> 1개", len(r.json()) == 1)

        r = await c.get("/api/pubs", params={"fandom": "Hanwha Eagles"})
        check("fandom=Hanwha Eagles -> 1개", len(r.json()) == 1)

        r = await c.get("/api/pubs", params={"fandom": "KT Wiz"})
        check("fandom=KT Wiz -> 0개", len(r.json()) == 0)

        r = await c.get("/api/pubs", params={"fandom": "Samsung Lions"})
        check("fandom=Samsung Lions -> 0개", len(r.json()) == 0)

        print()
        print("=== 8. GET /api/pubs?audio= 필터 ===")
        r = await c.get("/api/pubs", params={"audio": "ON"})
        check("audio=ON -> 2개", len(r.json()) == 2, f"got {len(r.json())}")
        for p in r.json():
            check(f"  {p['name']} audio=ON", p["static_spec"]["audio_status"] == "ON")

        r = await c.get("/api/pubs", params={"audio": "OFF"})
        check("audio=OFF -> 1개", len(r.json()) == 1, f"got {len(r.json())}")
        check("  OFF 펍=이글스 라운지", r.json()[0]["name"] == "이글스 라운지")

        r = await c.get("/api/pubs", params={"audio": "UNKNOWN"})
        check("audio=UNKNOWN -> 0개", len(r.json()) == 0)

        print()
        print("=== 9. 복합 필터 ===")
        r = await c.get("/api/pubs", params={"fandom": "LG Twins", "audio": "ON"})
        check("LG Twins + ON -> 1개", len(r.json()) == 1)

        r = await c.get("/api/pubs", params={"fandom": "LG Twins", "audio": "OFF"})
        check("LG Twins + OFF -> 0개", len(r.json()) == 0)

        r = await c.get("/api/pubs", params={"fandom": "Hanwha Eagles", "audio": "OFF"})
        check("Hanwha Eagles + OFF -> 1개", len(r.json()) == 1)

        print()
        print("=== 10. GET /api/pubs/{pub_id} -- 단일 조회 ===")
        r = await c.get("/api/pubs/pub-001")
        check("pub-001 조회 200", r.status_code == 200)
        check("올바른 pub_id", r.json()["pub_id"] == "pub-001")

        r = await c.get("/api/pubs/pub-002")
        check("pub-002 조회 200", r.status_code == 200)

        r = await c.get("/api/pubs/pub-003")
        check("pub-003 조회 200", r.status_code == 200)

        r = await c.get("/api/pubs/nonexistent")
        check("존재하지 않는 ID -> 404", r.status_code == 404, f"status={r.status_code}")

        print()
        print("=== 11. POST /api/extract-spec ===")
        r = await c.post("/api/extract-spec", json={"reviews": ["좋은 펍입니다"]})
        check("extract-spec 200", r.status_code == 200)
        spec = r.json()
        check("main_fandom 반환", "main_fandom" in spec)
        check("screen_quality 반환", "screen_quality" in spec)
        check("audio_status 반환", "audio_status" in spec)
        check("reservation_policy 반환", "reservation_policy" in spec)
        check("ai_summary 반환", "ai_summary" in spec)
        check("source_evidence (list)", isinstance(spec.get("source_evidence"), list))
        check("audio_status 유효값", spec["audio_status"] in ("ON", "OFF", "UNKNOWN"))
        check("더미 응답 (API키 없음)", spec["main_fandom"] == "Neutral")

        r = await c.post("/api/extract-spec", json={"reviews": "not a list"})
        check("잘못된 입력 string -> 400", r.status_code == 400, f"status={r.status_code}")

        r = await c.post("/api/extract-spec", json={})
        check("reviews 없음 -> 400", r.status_code == 400, f"status={r.status_code}")

        r = await c.post("/api/extract-spec", json={"reviews": []})
        check("빈 리스트 -> 400", r.status_code == 400, f"status={r.status_code}")

        print()
        print("=== 12. HTML 구조 상세 검증 ===")
        r = await c.get("/")
        h = r.text
        check('lang="ko"', 'lang="ko"' in h)
        check("viewport user-scalable=no", "user-scalable=no" in h)
        check("title=BaseCamp", "<title>BaseCamp" in h)
        check("header id=app-header", 'id="app-header"' in h)
        check("logo 클래스", 'class="logo"' in h)
        check("filter-toggle 버튼", 'id="filter-toggle"' in h)
        check("aria-label 접근성", 'aria-label=' in h)
        check("filter-panel hidden", 'class="filter-panel hidden"' in h)
        check("fandom-filter select", 'id="fandom-filter"' in h)
        check("audio-filter select", 'id="audio-filter"' in h)
        check("filter-reset 버튼", 'id="filter-reset"' in h)
        check("map div", 'id="map"' in h)
        check("pub-detail bottom-sheet", 'id="pub-detail"' in h)
        check("sheet-handle", 'class="sheet-handle"' in h)
        check("sheet-content", 'class="sheet-content"' in h)
        check("detail-name h2", 'id="detail-name"' in h)
        check("detail-fandom-badge", 'id="detail-fandom-badge"' in h)
        check("detail-screen", 'id="detail-screen"' in h)
        check("detail-audio", 'id="detail-audio"' in h)
        check("detail-reservation", 'id="detail-reservation"' in h)
        check("detail-summary", 'id="detail-summary"' in h)
        check("detail-sources", 'id="detail-sources"' in h)
        check("spec-label 스크린", ">스크린<" in h)
        check("spec-label 중계 소리", ">중계 소리<" in h)
        check("spec-label 예약", ">예약<" in h)

        print()
        print("=== 13. 법적 가드레일 검증 ===")
        all_files = {}
        for path in ["/static/index.html", "/static/css/style.css", "/static/js/app.js"]:
            r = await c.get(path)
            all_files[path] = r.text

        all_code = " ".join(all_files.values())

        forbidden_words = ["티빙", "무료 시청", "공짜 중계", "불법 스트리밍"]
        for word in forbidden_words:
            check(f'금지어 "{word}" 없음 (프론트)', word not in all_code)

        # 백엔드 파일도 검증
        import os
        backend_files = ["seed_data.py", "spec_extractor.py", "models.py", "main.py"]
        for fname in backend_files:
            fpath = os.path.join(os.path.dirname(__file__) if "__file__" in dir() else ".", fname)
            try:
                with open(fname, "r", encoding="utf-8") as f:
                    content = f.read()
                for word in forbidden_words:
                    check(f'금지어 "{word}" 없음 ({fname})', word not in content)
            except:
                pass

        # 이미지 파일 참조 확인 (로고/엠블럼)
        check("프론트에 .png 이미지 없음", ".png" not in all_code)
        check("프론트에 .jpg 이미지 없음", ".jpg" not in all_code)

        print()
        print("=== 14. spec_extractor.py 시스템 프롬프트 검증 ===")
        with open("spec_extractor.py", "r", encoding="utf-8") as f:
            extractor_code = f.read()
        check("SYSTEM_PROMPT 정의", "SYSTEM_PROMPT" in extractor_code)
        check("법적 가드레일 포함", "법적 가드레일" in extractor_code)
        check("10개 구단 영문명 포함", all(t in extractor_code for t in teams))
        check("JSON 형식 지정", "JSON 형식" in extractor_code)
        check("AsyncAnthropic 사용", "AsyncAnthropic" in extractor_code)
        check("LangChain 미사용", "langchain" not in extractor_code.lower())
        check("폴백 응답 구현", "_get_fallback_response" in extractor_code)
        check("API 키 체크", "sk-ant-xxxxx" in extractor_code)

        print()
        print("=== 15. models.py 스키마 검증 ===")
        with open("models.py", "r", encoding="utf-8") as f:
            models_code = f.read()
        check("DeclarativeBase 사용", "DeclarativeBase" in models_code)
        check("Pub 모델", "class Pub" in models_code)
        check("PubResponse 스키마", "class PubResponse" in models_code)
        check("LocationSchema", "class LocationSchema" in models_code)
        check("StaticSpecSchema", "class StaticSpecSchema" in models_code)
        check("SpecExtractorResponse", "class SpecExtractorResponse" in models_code)
        check("pub_to_response 함수", "def pub_to_response" in models_code)
        check("from_attributes = True", "from_attributes = True" in models_code)

        print()
        print("=== 16. database.py 검증 ===")
        with open("database.py", "r", encoding="utf-8") as f:
            db_code = f.read()
        check("create_async_engine", "create_async_engine" in db_code)
        check("async_sessionmaker", "async_sessionmaker" in db_code)
        check("init_db 함수", "async def init_db" in db_code)
        check("get_session 함수", "async def get_session" in db_code)

        print()
        print("=== 17. main.py 엔드포인트 검증 ===")
        with open("main.py", "r", encoding="utf-8") as f:
            main_code = f.read()
        check('GET "/" 엔드포인트', '@app.get("/")' in main_code)
        check('GET "/api/pubs" 엔드포인트', '@app.get("/api/pubs")' in main_code)
        check('GET "/api/pubs/{pub_id}" 엔드포인트', '@app.get("/api/pubs/{pub_id}")' in main_code)
        check('POST "/api/extract-spec" 엔드포인트', '@app.post("/api/extract-spec")' in main_code)
        check("lifespan 컨텍스트", "asynccontextmanager" in main_code)
        check("StaticFiles 마운트", "StaticFiles" in main_code)
        check("reload=True", "reload=True" in main_code)

    print()
    print("=" * 50)
    print(f"  TOTAL: {PASS + FAIL} tests")
    print(f"  PASS:  {PASS}")
    print(f"  FAIL:  {FAIL}")
    print("=" * 50)
    if FAIL > 0:
        sys.exit(1)
    else:
        print("  ALL TESTS PASSED!")

asyncio.run(main())
