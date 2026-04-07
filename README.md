# BaseCamp — KBO 스포츠 펍 하이퍼로컬 지도

KBO 야구 시즌에 "오늘 경기를 어디서 볼까?"를 해결하는 하이퍼로컬 스포츠 펍 지도 서비스.

## 핵심 기능

- **팬덤(Fandom):** 이 펍은 어느 팀 팬이 많은가?
- **시각(Vision):** 스크린/빔프로젝터 사양은?
- **청각(Audio):** 야구 중계 해설이 들리는가?

## 실행 방법

```bash
# 1. 가상환경 생성 및 활성화
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 2. 의존성 설치
pip install -r requirements.txt

# 3. 환경변수 설정
cp .env.example .env
# .env 파일에 ANTHROPIC_API_KEY 입력 (없으면 더미 응답 사용)

# 4. 서버 실행
python main.py

# 5. 브라우저에서 확인
# http://localhost:8000
```

## API 엔드포인트

| Method | Path | 설명 |
|--------|------|------|
| GET | `/` | 메인 페이지 |
| GET | `/api/pubs` | 전체 펍 목록 (쿼리: `fandom`, `audio`) |
| GET | `/api/pubs/{pub_id}` | 단일 펍 상세 |
| POST | `/api/extract-spec` | 리뷰 텍스트 → 스펙 추출 (LLM) |

## 기술 스택

- **Backend:** FastAPI + SQLAlchemy (async) + SQLite
- **Frontend:** Vanilla JS + Leaflet.js + OpenStreetMap (CartoDB Dark)
- **LLM:** Anthropic Claude API (직접 호출, LangChain 미사용)
