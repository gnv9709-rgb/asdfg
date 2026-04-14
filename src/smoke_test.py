"""오프라인 스모크 테스트.

네트워크/RSS 나 Claude API 가 없어도 카드 렌더링 파이프라인이 제대로
동작하는지 한 방에 확인할 수 있도록 mock NewsItem + CardCopy 한 세트를
돌려 카드 5장 + zip + preview 까지 생성한다.

사용:
    python -m src.smoke_test

(Pretendard 폰트는 첫 실행 시에만 네트워크로 한 번 다운로드한다.)
"""

from __future__ import annotations

from datetime import datetime

from .card_generator import generate_series
from .export import export_contact_sheet, export_zip
from .fetch_news import NewsItem
from .summarize import CardCopy


SAMPLE_ITEM = NewsItem(
    title="한국 4월 수출 전년比 8.2% 증가, 반도체가 견인",
    link="https://example.com/news/sample",
    summary="4월 수출이 전년 동월 대비 8.2% 증가한 579억 달러로 집계됐다.",
    source="한국경제",
    published=datetime(2026, 4, 14, 9, 0, 0),
    body="산업통상자원부는 4월 수출액이 579억 달러로 집계됐다고 밝혔다.",
)

SAMPLE_COPY = CardCopy(
    headline="4월 수출 8.2% 증가",
    subhead="반도체 호조로 15개월 연속 플러스",
    bullets=[
        "4월 수출 579억 달러로 전년 동월 대비 8.2% 증가",
        "반도체 수출이 32% 급증하며 증가세를 주도",
        "무역수지는 18개월 연속 흑자 행진 지속",
    ],
    takeaway="반도체 회복이 한국 수출의 핵심 동력이다",
)


def main() -> int:
    print("[smoke] 카드 시리즈 렌더링...")
    series = generate_series(SAMPLE_ITEM, SAMPLE_COPY)
    for p in series.paths:
        print(f"   {p}")

    print("[smoke] zip export...")
    zip_path = export_zip(series)
    print(f"   {zip_path}")

    print("[smoke] contact sheet preview...")
    preview_path = export_contact_sheet(series)
    print(f"   {preview_path}")

    print("[smoke] OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
