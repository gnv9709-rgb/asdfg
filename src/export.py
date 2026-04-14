"""카드뉴스 시리즈의 추가 출력 포맷 (ZIP 묶음, 콘택트 시트 미리보기)."""

from __future__ import annotations

import zipfile
from pathlib import Path
from typing import Sequence

from PIL import Image

from .card_generator import RenderedSeries
from .config import BG_COLOR, DIVIDER_COLOR


def export_zip(series: RenderedSeries) -> Path:
    """한 시리즈의 모든 카드를 zip 한 덩어리로 묶어 저장한다.

    zip 은 각 시리즈 폴더 옆에 ``<폴더명>.zip`` 으로 남긴다.
    """
    if not series.paths:
        raise ValueError("시리즈에 카드가 없습니다.")

    base_dir = series.paths[0].parent
    zip_path = base_dir.with_suffix(".zip")

    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in series.paths:
            zf.write(p, arcname=p.name)

    return zip_path


def export_contact_sheet(
    series: RenderedSeries,
    scale: float = 0.33,
    gap: int = 24,
) -> Path:
    """시리즈 전체 카드를 가로로 이어붙인 미리보기 PNG 를 만든다.

    Slack/문서 프리뷰에 쓰기 좋은 용도. 실제 업로드용은 아님.
    """
    if not series.paths:
        raise ValueError("시리즈에 카드가 없습니다.")

    thumbs = []
    for p in series.paths:
        with Image.open(p) as img:
            w = max(1, int(img.width * scale))
            h = max(1, int(img.height * scale))
            thumbs.append(img.convert("RGB").resize((w, h), Image.LANCZOS))

    tw = thumbs[0].width
    th = thumbs[0].height
    total_w = tw * len(thumbs) + gap * (len(thumbs) + 1)
    total_h = th + gap * 2

    sheet = Image.new("RGB", (total_w, total_h), BG_COLOR)

    # 상하 테두리 라인
    from PIL import ImageDraw

    draw = ImageDraw.Draw(sheet)
    draw.line([(0, 0), (total_w, 0)], fill=DIVIDER_COLOR, width=2)
    draw.line([(0, total_h - 1), (total_w, total_h - 1)], fill=DIVIDER_COLOR, width=2)

    x = gap
    for thumb in thumbs:
        sheet.paste(thumb, (x, gap))
        x += tw + gap

    base_dir = series.paths[0].parent
    out_path = base_dir.with_name(base_dir.name + "_preview.png")
    sheet.save(out_path, format="PNG", optimize=True)
    return out_path


def export_many(
    all_series: Sequence[RenderedSeries],
    do_zip: bool = False,
    do_preview: bool = False,
) -> dict[Path, dict[str, Path]]:
    """여러 시리즈에 대해 선택된 export 를 수행하고 경로를 반환한다."""
    result: dict[Path, dict[str, Path]] = {}
    for s in all_series:
        entry: dict[str, Path] = {}
        if do_zip:
            entry["zip"] = export_zip(s)
        if do_preview:
            entry["preview"] = export_contact_sheet(s)
        if entry:
            result[s.paths[0].parent] = entry
    return result
