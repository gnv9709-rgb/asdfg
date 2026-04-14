"""카드뉴스 생성 전역 설정 (사이즈, 색상, 경로 등)."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# ---------------------------------------------------------------------------
# Canvas / layout
# ---------------------------------------------------------------------------

# 인스타그램 4:5 비율 권장 사이즈
CARD_WIDTH = 1080
CARD_HEIGHT = 1350
CARD_SIZE = (CARD_WIDTH, CARD_HEIGHT)

# 안쪽 여백 (좌우 동일)
PADDING_X = 90
PADDING_Y = 110

# 텍스트가 배치될 실제 영역
CONTENT_WIDTH = CARD_WIDTH - PADDING_X * 2

# ---------------------------------------------------------------------------
# Color palette (경제 뉴스 톤: 딥 네이비 + 포인트 레드)
# ---------------------------------------------------------------------------

BG_COLOR = (250, 250, 252)           # 오프 화이트
PRIMARY_COLOR = (20, 36, 70)         # 딥 네이비
ACCENT_COLOR = (220, 53, 69)         # 포인트 레드 (상승/강조)
SUBTLE_COLOR = (120, 128, 145)       # 서브 텍스트
DIVIDER_COLOR = (225, 228, 235)
CARD_TAG_BG = (20, 36, 70)
CARD_TAG_FG = (255, 255, 255)

# ---------------------------------------------------------------------------
# Typography
# ---------------------------------------------------------------------------

FONT_TITLE_SIZE = 78
FONT_SUBTITLE_SIZE = 44
FONT_BODY_SIZE = 46
FONT_CAPTION_SIZE = 32
FONT_TAG_SIZE = 30

LINE_HEIGHT_RATIO = 1.35

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = BASE_DIR / "assets"
FONTS_DIR = ASSETS_DIR / "fonts"
OUTPUT_DIR = BASE_DIR / "output"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
FONTS_DIR.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# Runtime (env)
# ---------------------------------------------------------------------------

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-haiku-4-5-20251001")
RSS_URL = os.getenv("RSS_URL", "https://rss.hankyung.com/feed/economy.xml")
NEWS_COUNT = int(os.getenv("NEWS_COUNT", "3"))

# 카드 시리즈 당 본문 카드 수 (요약 bullet 수와 연동)
BODY_CARDS_PER_STORY = 3
