import argparse
import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv()

from crawler.pipeline import (
    run_full_pipeline,
    run_phase1_only,
    run_phase2_only,
    run_phase3_only,
    run_phase4_only,
    resume_pipeline,
    test_single_url,
    show_status,
)


def main():
    parser = argparse.ArgumentParser(description="BaseCamp 크롤링 파이프라인")
    parser.add_argument("--full", action="store_true", help="전체 파이프라인 실행")
    parser.add_argument("--phase1", action="store_true", help="Phase 1: URL 수집")
    parser.add_argument("--phase2", action="store_true", help="Phase 2: 본문 크롤링")
    parser.add_argument("--phase3", action="store_true", help="Phase 3: LLM 처리")
    parser.add_argument("--phase4", action="store_true", help="Phase 4: DB 적재")
    parser.add_argument("--resume", action="store_true", help="중단된 곳부터 재개")
    parser.add_argument("--status", action="store_true", help="진행 상황 출력")
    parser.add_argument("--test-single", type=str, metavar="URL", help="단일 URL 테스트")
    args = parser.parse_args()

    if args.status:
        show_status()
        return

    if args.full:
        asyncio.run(run_full_pipeline())
    elif args.phase1:
        asyncio.run(run_phase1_only())
    elif args.phase2:
        asyncio.run(run_phase2_only())
    elif args.phase3:
        asyncio.run(run_phase3_only())
    elif args.phase4:
        asyncio.run(run_phase4_only())
    elif args.resume:
        asyncio.run(resume_pipeline())
    elif args.test_single:
        asyncio.run(test_single_url(args.test_single))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
