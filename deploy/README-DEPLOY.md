# BaseCamp 배포 가이드

## 방법 A: Railway (PaaS, 권장)

1. GitHub에 코드 푸시
2. Railway 계정 생성 (https://railway.app)
3. "New Project" → "Deploy from GitHub Repo" 선택
4. 환경변수 설정 (Settings → Variables):
   - ANTHROPIC_API_KEY
   - NAVER_CLIENT_ID
   - NAVER_CLIENT_SECRET
   - ENVIRONMENT=production
   - DATABASE_URL=sqlite+aiosqlite:///./basecamp.db
   - ADMIN_TOKEN=(보안 토큰)
5. Railway가 Dockerfile을 감지하여 자동 빌드/배포
6. 커스텀 도메인 연결: Settings → Domains → 도메인 추가
7. DNS 설정: 도메인 제공업체에서 CNAME 레코드 추가

### Railway Cron 설정
- Dashboard → New Service → Cron Job
- Schedule: `0 19 * * 0` (매주 일요일 19:00 UTC = 월요일 04:00 KST)
- Command: `python scripts/scheduled_crawl.py`

## 방법 B: VPS (AWS Lightsail / Vultr)

1. VPS 생성 (Ubuntu 24.04, 1GB RAM, $5/월)
2. SSH 접속 후:
   ```bash
   # Docker 설치
   curl -fsSL https://get.docker.com | sh
   sudo usermod -aG docker $USER

   # 코드 클론
   git clone https://github.com/your-repo/basecamp.git
   cd basecamp

   # 환경변수 설정
   cp .env.production.example .env.production
   nano .env.production  # API 키 입력

   # Caddyfile 도메인 수정
   nano Caddyfile  # basecamp.kr → 실제 도메인

   # 빌드 & 실행
   docker compose -f docker-compose.prod.yml up -d --build

   # DNS 설정: 도메인의 A 레코드 → VPS IP
   # SSL은 Caddy가 자동 발급 (DNS 전파 후 수분 내)
   ```

### VPS Cron 설정
```bash
crontab -e
# 아래 추가:
0 19 * * 0 docker exec basecamp-app-1 python scripts/scheduled_crawl.py >> /var/log/basecamp-crawl.log 2>&1
0 20 * * 1 docker exec basecamp-app-1 python scripts/generate_sitemap.py >> /var/log/basecamp-sitemap.log 2>&1
```

## 크롤링 데이터 초기 적재

배포 후, 크롤링 파이프라인을 1회 실행하여 데이터를 채웁니다:
```bash
# VPS에서
docker exec -it basecamp-app-1 python scripts/run_crawl.py --full

# 또는 Railway에서
railway run python scripts/run_crawl.py --full
```

## 모니터링 설정

### UptimeRobot (무료)
- Monitor Type: HTTP(s)
- URL: https://your-domain/health
- Monitoring Interval: 5 minutes
- Alert Contacts: 이메일 또는 Slack

### Slack 알림 (선택)
- .env.production에 SLACK_WEBHOOK_URL 설정
- 크롤링 실패 시 자동 알림

## 확인

- https://your-domain/ → 지도 표시
- https://your-domain/health → {"status": "ok"}
- https://your-domain/api/stats → 크롤링 통계
- https://your-domain/admin/dashboard?token=xxx → 어드민 대시보드

## 수동 교체 필요 파일

- `static/favicon.ico` — 16x16, 32x32 야구공 모티프 아이콘
- `static/og-image.png` — 1200x630 Open Graph 미리보기 이미지
