"""Pretendard 한글 폰트를 assets/fonts 에 캐시하고 로드한다."""

from __future__ import annotations

from pathlib import Path

import requests
from PIL import ImageFont

from .config import FONTS_DIR

# Pretendard 공식 CDN (GitHub raw)
_PRETENDARD_BASE = (
    "https://github.com/orioncactus/pretendard/raw/main/"
    "packages/pretendard/dist/public/static"
)

_FONT_FILES = {
    "bold": "Pretendard-Bold.ttf",
    "semibold": "Pretendard-SemiBold.ttf",
    "regular": "Pretendard-Regular.ttf",
}


def _ensure_font(weight: str) -> Path:
    filename = _FONT_FILES[weight]
    path = FONTS_DIR / filename
    if path.exists() and path.stat().st_size > 0:
        return path

    url = f"{_PRETENDARD_BASE}/{filename}"
    resp = requests.get(url, timeout=30)
    resp.raise_for_status()
    path.write_bytes(resp.content)
    return path


def load_font(weight: str, size: int) -> ImageFont.FreeTypeFont:
    """주어진 굵기/크기의 Pretendard 폰트 객체를 반환한다.

    최초 호출 시 폰트 파일이 없으면 GitHub 에서 다운로드해 캐시한다.
    """
    if weight not in _FONT_FILES:
        raise ValueError(f"unknown weight: {weight}")
    path = _ensure_font(weight)
    return ImageFont.truetype(str(path), size=size)
