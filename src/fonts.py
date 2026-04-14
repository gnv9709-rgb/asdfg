"""Pretendard 한글 폰트를 assets/fonts 에 캐시하고 로드한다.

Pretendard 공식 배포물은 GitHub Release 의 zip 파일로 제공된다.
(raw 경로는 자주 바뀌어 안정적이지 않음.) 최초 1회 릴리스 zip 을 내려받아
필요한 weight 의 OTF 파일만 ``assets/fonts/`` 에 꺼내둔다.
"""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

import requests
from PIL import ImageFont

from .config import FONTS_DIR

_PRETENDARD_VERSION = "1.3.9"
_PRETENDARD_ZIP_URL = (
    f"https://github.com/orioncactus/pretendard/releases/download/"
    f"v{_PRETENDARD_VERSION}/Pretendard-{_PRETENDARD_VERSION}.zip"
)

# ZIP 내부 경로 → weight 이름 매핑
_ZIP_MEMBER_BY_WEIGHT = {
    "bold": "public/static/Pretendard-Bold.otf",
    "semibold": "public/static/Pretendard-SemiBold.otf",
    "regular": "public/static/Pretendard-Regular.otf",
}

_LOCAL_FILENAME_BY_WEIGHT = {
    "bold": "Pretendard-Bold.otf",
    "semibold": "Pretendard-SemiBold.otf",
    "regular": "Pretendard-Regular.otf",
}


def _all_cached() -> bool:
    return all(
        (FONTS_DIR / name).exists() and (FONTS_DIR / name).stat().st_size > 0
        for name in _LOCAL_FILENAME_BY_WEIGHT.values()
    )


def _download_and_extract() -> None:
    """Pretendard release zip 을 내려받아 필요한 weight 들만 꺼낸다."""
    resp = requests.get(_PRETENDARD_ZIP_URL, timeout=60)
    resp.raise_for_status()

    with zipfile.ZipFile(io.BytesIO(resp.content)) as zf:
        names = set(zf.namelist())
        for weight, member in _ZIP_MEMBER_BY_WEIGHT.items():
            if member not in names:
                raise RuntimeError(
                    f"Pretendard zip 안에서 {member} 를 찾지 못했습니다."
                )
            target = FONTS_DIR / _LOCAL_FILENAME_BY_WEIGHT[weight]
            with zf.open(member) as src:
                target.write_bytes(src.read())


def _ensure_fonts() -> None:
    if _all_cached():
        return
    FONTS_DIR.mkdir(parents=True, exist_ok=True)
    _download_and_extract()


def load_font(weight: str, size: int) -> ImageFont.FreeTypeFont:
    """주어진 굵기/크기의 Pretendard 폰트 객체를 반환한다.

    최초 호출 시 폰트 파일이 없으면 GitHub Release zip 을 내려받아 캐시한다.
    """
    if weight not in _LOCAL_FILENAME_BY_WEIGHT:
        raise ValueError(f"unknown weight: {weight}")
    _ensure_fonts()
    path = FONTS_DIR / _LOCAL_FILENAME_BY_WEIGHT[weight]
    return ImageFont.truetype(str(path), size=size)
