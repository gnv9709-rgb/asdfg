"""Claude API 로 카드뉴스 카피를 생성한다."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import List

from anthropic import Anthropic

from .config import (
    ANTHROPIC_API_KEY,
    BODY_CARDS_PER_STORY,
    CLAUDE_MODEL,
)
from .fetch_news import NewsItem


@dataclass
class CardCopy:
    """하나의 뉴스에 대해 카드 시리즈에 쓸 모든 문구."""
    headline: str          # 표지 카드의 큰 제목 (짧게)
    subhead: str           # 표지 카드의 한 줄 설명
    bullets: List[str]     # 본문 카드 각 장에 들어갈 요약 (BODY_CARDS_PER_STORY 개)
    takeaway: str          # 마무리 카드의 핵심 한 줄


_SYSTEM_PROMPT = """너는 한국 경제 뉴스를 SNS 카드뉴스 용 카피로 다듬는 편집자다.
출력은 반드시 JSON 한 개로, 다른 설명 없이 코드블록도 없이 순수 JSON만 반환한다.
모든 문구는 한국어로 작성한다.
문체는 명료하고, 과장된 표현이나 이모지는 쓰지 않는다."""


def _build_user_prompt(item: NewsItem, bullets_count: int) -> str:
    source_text = (item.body or item.summary or item.title)[:4000]
    return f"""다음 뉴스 기사를 읽고, 아래 스키마에 맞게 카드뉴스 카피를 만들어라.

[기사 제목]
{item.title}

[출처]
{item.source}

[본문]
{source_text}

[요구 스키마]
{{
  "headline": "표지 카드의 굵은 제목. 18자 이내. 핵심 단어 위주.",
  "subhead": "표지 카드의 한 줄 부제. 35자 이내.",
  "bullets": [
    "본문 카드 1장에 들어갈 요약. 한 문장, 45자 이내.",
    "본문 카드 2장에 들어갈 요약. 한 문장, 45자 이내.",
    "본문 카드 3장에 들어갈 요약. 한 문장, 45자 이내."
  ],
  "takeaway": "마무리 카드의 한 줄 인사이트. 40자 이내."
}}

- bullets 배열은 정확히 {bullets_count}개여야 한다.
- 숫자/고유명사는 기사에서 그대로 인용하고 추측하지 않는다.
- JSON 외의 텍스트는 절대 출력하지 마라."""


def _extract_json(text: str) -> dict:
    """모델이 혹시 앞뒤에 설명을 붙였을 때도 JSON 블록만 뽑아낸다."""
    text = text.strip()
    if text.startswith("{") and text.endswith("}"):
        return json.loads(text)
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        raise ValueError(f"모델 응답에서 JSON 을 찾지 못했습니다: {text[:200]}")
    return json.loads(match.group(0))


def summarize(item: NewsItem, bullets_count: int = BODY_CARDS_PER_STORY) -> CardCopy:
    if not ANTHROPIC_API_KEY:
        raise RuntimeError(
            "ANTHROPIC_API_KEY 가 설정되지 않았습니다. .env 파일을 확인하세요."
        )

    client = Anthropic(api_key=ANTHROPIC_API_KEY)
    message = client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=800,
        system=_SYSTEM_PROMPT,
        messages=[
            {"role": "user", "content": _build_user_prompt(item, bullets_count)},
        ],
    )

    raw = "".join(
        block.text for block in message.content if getattr(block, "type", "") == "text"
    )
    data = _extract_json(raw)

    bullets = list(data.get("bullets", []))
    if len(bullets) < bullets_count:
        bullets += [""] * (bullets_count - len(bullets))
    bullets = bullets[:bullets_count]

    return CardCopy(
        headline=str(data.get("headline", item.title)).strip(),
        subhead=str(data.get("subhead", "")).strip(),
        bullets=[str(b).strip() for b in bullets],
        takeaway=str(data.get("takeaway", "")).strip(),
    )
