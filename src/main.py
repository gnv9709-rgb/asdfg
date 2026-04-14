"""국내 경제 뉴스를 카드뉴스 이미지 시리즈로 자동 생성하는 CLI.

사용 예)

    python -m src.main                 # .env 의 기본 설정대로 실행
    python -m src.main --count 5       # 뉴스 5건
    python -m src.main --rss <url>     # RSS URL 직접 지정
    python -m src.main --dry-run       # Claude API 호출 없이 더미 카피로 확인
"""

from __future__ import annotations

import argparse
import sys
import traceback
from typing import List

from .card_generator import RenderedSeries, generate_series
from .config import NEWS_COUNT, RSS_URL
from .export import export_contact_sheet, export_zip
from .fetch_news import NewsItem, fetch_news
from .summarize import CardCopy, summarize


def _dry_run_copy(item: NewsItem) -> CardCopy:
    """API 키 없이 레이아웃을 점검할 때 쓰는 더미 카피."""
    base = item.summary or item.title
    chunk = [base[i : i + 40] for i in range(0, min(len(base), 120), 40)]
    while len(chunk) < 3:
        chunk.append("핵심 내용 요약 자리")
    return CardCopy(
        headline=item.title[:18],
        subhead=(item.summary or item.title)[:35],
        bullets=chunk[:3],
        takeaway="오늘의 경제 한 줄 인사이트",
    )


def build_series(
    items: List[NewsItem],
    dry_run: bool = False,
    do_zip: bool = False,
    do_preview: bool = False,
) -> List[RenderedSeries]:
    results: List[RenderedSeries] = []
    for i, item in enumerate(items, start=1):
        print(f"[{i}/{len(items)}] {item.title}")
        try:
            copy = _dry_run_copy(item) if dry_run else summarize(item)
        except Exception as exc:  # noqa: BLE001
            print(f"  ! 요약 실패: {exc}")
            traceback.print_exc()
            continue

        try:
            series = generate_series(item, copy)
        except Exception as exc:  # noqa: BLE001
            print(f"  ! 카드 생성 실패: {exc}")
            traceback.print_exc()
            continue

        for p in series.paths:
            print(f"    - {p}")

        if do_zip:
            try:
                zip_path = export_zip(series)
                print(f"    [zip]     {zip_path}")
            except Exception as exc:  # noqa: BLE001
                print(f"    ! zip 실패: {exc}")

        if do_preview:
            try:
                preview_path = export_contact_sheet(series)
                print(f"    [preview] {preview_path}")
            except Exception as exc:  # noqa: BLE001
                print(f"    ! preview 실패: {exc}")

        results.append(series)
    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="국내 경제 뉴스 카드뉴스 자동 생성기",
    )
    parser.add_argument("--count", type=int, default=NEWS_COUNT, help="생성할 뉴스 건수")
    parser.add_argument("--rss", type=str, default=RSS_URL, help="사용할 RSS URL")
    parser.add_argument(
        "--no-body",
        action="store_true",
        help="기사 본문 크롤링을 건너뛴다 (요약 품질이 떨어질 수 있음)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Claude API 를 호출하지 않고 더미 카피로 이미지만 생성",
    )
    parser.add_argument(
        "--zip",
        action="store_true",
        help="각 시리즈를 하나의 zip 파일로도 묶어 저장",
    )
    parser.add_argument(
        "--preview",
        action="store_true",
        help="시리즈 전체를 가로로 이어붙인 미리보기 PNG 를 추가 생성",
    )
    args = parser.parse_args(argv)

    print(f"RSS: {args.rss}")
    print(f"count: {args.count}")

    items = fetch_news(
        rss_url=args.rss,
        limit=args.count,
        enrich_body=not args.no_body,
    )
    if not items:
        print("가져올 뉴스가 없습니다. RSS URL 을 확인하세요.", file=sys.stderr)
        return 1

    results = build_series(
        items,
        dry_run=args.dry_run,
        do_zip=args.zip,
        do_preview=args.preview,
    )
    print()
    print(f"완료: {len(results)}건의 카드뉴스 시리즈를 생성했습니다.")
    return 0 if results else 2


if __name__ == "__main__":
    raise SystemExit(main())
