"""Pillow 로 1080x1350 카드 이미지를 그린다."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import List, Sequence

from PIL import Image, ImageDraw, ImageFont

from .config import (
    ACCENT_COLOR,
    BG_COLOR,
    CARD_HEIGHT,
    CARD_SIZE,
    CARD_TAG_BG,
    CARD_TAG_FG,
    CARD_WIDTH,
    CONTENT_WIDTH,
    DIVIDER_COLOR,
    FONT_BODY_SIZE,
    FONT_CAPTION_SIZE,
    FONT_SUBTITLE_SIZE,
    FONT_TAG_SIZE,
    FONT_TITLE_SIZE,
    LINE_HEIGHT_RATIO,
    OUTPUT_DIR,
    PADDING_X,
    PADDING_Y,
    PRIMARY_COLOR,
    SUBTLE_COLOR,
)
from .fetch_news import NewsItem
from .fonts import load_font
from .summarize import CardCopy


# ---------------------------------------------------------------------------
# 텍스트 줄바꿈
# ---------------------------------------------------------------------------


def _text_width(font: ImageFont.FreeTypeFont, text: str) -> int:
    bbox = font.getbbox(text)
    return bbox[2] - bbox[0]


def wrap_text(text: str, font: ImageFont.FreeTypeFont, max_width: int) -> List[str]:
    """한국어/영어 혼합 텍스트를 단어 경계로 줄바꿈한다.

    공백으로 먼저 나누고, 한 단어가 너무 길면 글자 단위로 자른다.
    """
    if not text:
        return [""]

    words = text.split(" ")
    lines: List[str] = []
    current = ""

    def flush_char_wrap(word: str) -> None:
        nonlocal current
        buf = ""
        for ch in word:
            trial = buf + ch
            if _text_width(font, trial) <= max_width:
                buf = trial
            else:
                if buf:
                    lines.append(buf)
                buf = ch
        if buf:
            current = buf

    for word in words:
        candidate = f"{current} {word}" if current else word
        if _text_width(font, candidate) <= max_width:
            current = candidate
            continue

        if current:
            lines.append(current)
            current = ""

        if _text_width(font, word) <= max_width:
            current = word
        else:
            flush_char_wrap(word)

    if current:
        lines.append(current)

    return lines


def draw_wrapped(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont,
    xy: tuple[int, int],
    max_width: int,
    fill: tuple[int, int, int],
    line_height_ratio: float = LINE_HEIGHT_RATIO,
) -> int:
    """줄바꿈한 텍스트를 그리고, 마지막 줄의 다음 y 좌표를 반환한다."""
    lines = wrap_text(text, font, max_width)
    x, y = xy
    line_height = int(font.size * line_height_ratio)
    for line in lines:
        draw.text((x, y), line, font=font, fill=fill)
        y += line_height
    return y


# ---------------------------------------------------------------------------
# 공통 배경
# ---------------------------------------------------------------------------


def _new_canvas() -> Image.Image:
    img = Image.new("RGB", CARD_SIZE, BG_COLOR)
    draw = ImageDraw.Draw(img)
    # 상단 포인트 라인
    draw.rectangle([(0, 0), (CARD_WIDTH, 14)], fill=PRIMARY_COLOR)
    # 좌측 포인트 액센트
    draw.rectangle([(0, 0), (14, CARD_HEIGHT)], fill=ACCENT_COLOR)
    return img


def _draw_tag(
    draw: ImageDraw.ImageDraw,
    text: str,
    xy: tuple[int, int],
    font: ImageFont.FreeTypeFont,
    bg: tuple[int, int, int] = CARD_TAG_BG,
    fg: tuple[int, int, int] = CARD_TAG_FG,
) -> tuple[int, int]:
    pad_x, pad_y = 22, 12
    tw = _text_width(font, text)
    th = font.size
    x, y = xy
    draw.rounded_rectangle(
        [(x, y), (x + tw + pad_x * 2, y + th + pad_y * 2)],
        radius=12,
        fill=bg,
    )
    draw.text((x + pad_x, y + pad_y - 2), text, font=font, fill=fg)
    return (x + tw + pad_x * 2, y + th + pad_y * 2)


def _draw_footer(
    draw: ImageDraw.ImageDraw,
    source: str,
    page: str,
    caption_font: ImageFont.FreeTypeFont,
) -> None:
    # 하단 구분선
    line_y = CARD_HEIGHT - PADDING_Y + 30
    draw.line(
        [(PADDING_X, line_y), (CARD_WIDTH - PADDING_X, line_y)],
        fill=DIVIDER_COLOR,
        width=2,
    )

    draw.text(
        (PADDING_X, line_y + 24),
        source,
        font=caption_font,
        fill=SUBTLE_COLOR,
    )
    pw = _text_width(caption_font, page)
    draw.text(
        (CARD_WIDTH - PADDING_X - pw, line_y + 24),
        page,
        font=caption_font,
        fill=SUBTLE_COLOR,
    )


# ---------------------------------------------------------------------------
# 개별 카드
# ---------------------------------------------------------------------------


def render_cover_card(
    copy: CardCopy,
    item: NewsItem,
    page_label: str,
) -> Image.Image:
    img = _new_canvas()
    draw = ImageDraw.Draw(img)

    tag_font = load_font("semibold", FONT_TAG_SIZE)
    title_font = load_font("bold", FONT_TITLE_SIZE)
    subtitle_font = load_font("semibold", FONT_SUBTITLE_SIZE)
    caption_font = load_font("regular", FONT_CAPTION_SIZE)

    # 상단 태그
    _draw_tag(draw, "경제 브리핑", (PADDING_X, PADDING_Y), tag_font)

    # 날짜
    date_text = (
        item.published.strftime("%Y.%m.%d")
        if item.published
        else datetime.now().strftime("%Y.%m.%d")
    )
    dw = _text_width(caption_font, date_text)
    draw.text(
        (CARD_WIDTH - PADDING_X - dw, PADDING_Y + 18),
        date_text,
        font=caption_font,
        fill=SUBTLE_COLOR,
    )

    # 메인 타이틀
    title_y = PADDING_Y + 180
    next_y = draw_wrapped(
        draw,
        copy.headline or item.title,
        title_font,
        (PADDING_X, title_y),
        CONTENT_WIDTH,
        PRIMARY_COLOR,
        line_height_ratio=1.25,
    )

    # 액센트 바
    bar_y = next_y + 24
    draw.rectangle(
        [(PADDING_X, bar_y), (PADDING_X + 120, bar_y + 8)],
        fill=ACCENT_COLOR,
    )

    # 서브타이틀
    if copy.subhead:
        draw_wrapped(
            draw,
            copy.subhead,
            subtitle_font,
            (PADDING_X, bar_y + 40),
            CONTENT_WIDTH,
            SUBTLE_COLOR,
            line_height_ratio=1.4,
        )

    _draw_footer(draw, item.source, page_label, caption_font)
    return img


def render_body_card(
    bullet: str,
    index: int,
    total: int,
    copy: CardCopy,
    item: NewsItem,
    page_label: str,
) -> Image.Image:
    img = _new_canvas()
    draw = ImageDraw.Draw(img)

    tag_font = load_font("semibold", FONT_TAG_SIZE)
    number_font = load_font("bold", 140)
    body_font = load_font("semibold", FONT_BODY_SIZE)
    caption_font = load_font("regular", FONT_CAPTION_SIZE)
    small_head_font = load_font("semibold", FONT_SUBTITLE_SIZE - 6)

    _draw_tag(draw, f"POINT {index}/{total}", (PADDING_X, PADDING_Y), tag_font)

    # 큰 번호
    number_text = f"{index:02d}"
    draw.text(
        (PADDING_X, PADDING_Y + 170),
        number_text,
        font=number_font,
        fill=ACCENT_COLOR,
    )

    # 번호 아래 구분선
    line_y = PADDING_Y + 170 + int(number_font.size * 1.05)
    draw.line(
        [(PADDING_X, line_y), (PADDING_X + 160, line_y)],
        fill=PRIMARY_COLOR,
        width=6,
    )

    # 본문 bullet
    body_y = line_y + 60
    body_y = draw_wrapped(
        draw,
        bullet or "",
        body_font,
        (PADDING_X, body_y),
        CONTENT_WIDTH,
        PRIMARY_COLOR,
        line_height_ratio=1.4,
    )

    # 원 기사 제목을 작게 한번 더 상기
    if copy.headline:
        draw_wrapped(
            draw,
            f"— {copy.headline}",
            small_head_font,
            (PADDING_X, body_y + 60),
            CONTENT_WIDTH,
            SUBTLE_COLOR,
            line_height_ratio=1.3,
        )

    _draw_footer(draw, item.source, page_label, caption_font)
    return img


def render_outro_card(
    copy: CardCopy,
    item: NewsItem,
    page_label: str,
) -> Image.Image:
    img = _new_canvas()
    draw = ImageDraw.Draw(img)

    tag_font = load_font("semibold", FONT_TAG_SIZE)
    title_font = load_font("bold", FONT_TITLE_SIZE - 10)
    body_font = load_font("semibold", FONT_BODY_SIZE)
    caption_font = load_font("regular", FONT_CAPTION_SIZE)

    _draw_tag(
        draw,
        "TAKEAWAY",
        (PADDING_X, PADDING_Y),
        tag_font,
        bg=ACCENT_COLOR,
    )

    # 큰 인용 부호
    quote_font = load_font("bold", 220)
    draw.text(
        (PADDING_X, PADDING_Y + 80),
        "\u201c",
        font=quote_font,
        fill=DIVIDER_COLOR,
    )

    # 핵심 한 줄
    takeaway_y = PADDING_Y + 300
    next_y = draw_wrapped(
        draw,
        copy.takeaway or copy.subhead or copy.headline,
        title_font,
        (PADDING_X, takeaway_y),
        CONTENT_WIDTH,
        PRIMARY_COLOR,
        line_height_ratio=1.35,
    )

    # 출처 안내
    source_label = f"출처: {item.source}"
    draw_wrapped(
        draw,
        source_label,
        body_font,
        (PADDING_X, next_y + 80),
        CONTENT_WIDTH,
        SUBTLE_COLOR,
        line_height_ratio=1.3,
    )

    _draw_footer(draw, item.source, page_label, caption_font)
    return img


# ---------------------------------------------------------------------------
# 시리즈 생성
# ---------------------------------------------------------------------------


@dataclass
class RenderedSeries:
    """한 뉴스에 대해 생성된 모든 카드 이미지와 저장 경로."""
    item: NewsItem
    copy: CardCopy
    paths: List[Path]


def _safe_slug(text: str, max_len: int = 40) -> str:
    cleaned = "".join(
        ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in text
    )
    cleaned = cleaned.strip("_")
    return cleaned[:max_len] or "card"


def generate_series(
    item: NewsItem,
    copy: CardCopy,
    output_dir: Path = OUTPUT_DIR,
) -> RenderedSeries:
    """표지 + 본문 N장 + 마무리 카드를 모두 생성해 저장한다."""
    total_cards = 1 + len(copy.bullets) + 1

    base = output_dir / f"{datetime.now():%Y%m%d_%H%M%S}_{_safe_slug(item.title)}"
    base.mkdir(parents=True, exist_ok=True)

    paths: List[Path] = []

    def save(img: Image.Image, idx: int) -> None:
        p = base / f"{idx:02d}.png"
        img.save(p, format="PNG", optimize=True)
        paths.append(p)

    # 표지
    save(
        render_cover_card(copy, item, page_label=f"01 / {total_cards:02d}"),
        1,
    )

    # 본문
    for i, bullet in enumerate(copy.bullets, start=1):
        page = f"{i + 1:02d} / {total_cards:02d}"
        save(
            render_body_card(
                bullet=bullet,
                index=i,
                total=len(copy.bullets),
                copy=copy,
                item=item,
                page_label=page,
            ),
            i + 1,
        )

    # 마무리
    save(
        render_outro_card(
            copy,
            item,
            page_label=f"{total_cards:02d} / {total_cards:02d}",
        ),
        total_cards,
    )

    return RenderedSeries(item=item, copy=copy, paths=paths)


def generate_all(
    items: Sequence[NewsItem],
    copies: Sequence[CardCopy],
) -> List[RenderedSeries]:
    if len(items) != len(copies):
        raise ValueError("items 와 copies 의 길이가 다릅니다.")
    results: List[RenderedSeries] = []
    for item, copy in zip(items, copies):
        results.append(generate_series(item, copy))
    return results
