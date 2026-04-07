import asyncio
import os
import sys
from datetime import datetime, date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv()


def log_message(msg: str):
    timestamp = datetime.now().isoformat()
    log_line = f"[{timestamp}] {msg}"
    print(log_line)
    log_dir = "data/crawl_log"
    os.makedirs(log_dir, exist_ok=True)
    with open(f"{log_dir}/scheduled.log", "a", encoding="utf-8") as f:
        f.write(log_line + "\n")


async def send_alert(message: str):
    webhook_url = os.getenv("SLACK_WEBHOOK_URL")
    if not webhook_url:
        log_message(f"알림 (Slack 미설정): {message}")
        return
    import httpx
    try:
        async with httpx.AsyncClient() as client:
            await client.post(webhook_url, json={"text": f"\U0001f6a8 {message}"})
    except Exception as e:
        log_message(f"Slack 알림 전송 실패: {e}")


async def main():
    today = date.today()
    season_start = date(today.year, 3, 15)
    season_end = date(today.year, 11, 15)

    if not (season_start <= today <= season_end):
        log_message("시즌 외 기간 — 크롤링 스킵")
        return

    log_message("스케줄 크롤링 시작")

    try:
        from crawler.pipeline import run_full_pipeline
        await run_full_pipeline()
        log_message("스케줄 크롤링 완료")
    except Exception as e:
        log_message(f"스케줄 크롤링 실패: {e}")
        await send_alert(f"BaseCamp 크롤링 실패: {e}")


if __name__ == "__main__":
    asyncio.run(main())
