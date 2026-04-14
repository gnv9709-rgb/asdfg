"""RSS 피드에서 경제 뉴스를 가져온다."""

from __future__ import annotations

import html
import re
from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional

import feedparser
import requests
from bs4 import BeautifulSoup

from .config import NEWS_COUNT, RSS_URL


@dataclass
class NewsItem:
    title: str
    link: str
    summary: str        # RSS 에 포함된 짧은 설명(HTML 제거)
    source: str         # 언론사명
    published: Optional[datetime]
    body: str = ""      # 기사 본문(가능한 경우 크롤링으로 채움)


_TAG_RE = re.compile(r"<[^>]+>")


def _strip_html(raw: str) -> str:
    if not raw:
        return ""
    text = _TAG_RE.sub("", raw)
    return html.unescape(text).strip()


def _parse_published(entry) -> Optional[datetime]:
    if getattr(entry, "published_parsed", None):
        try:
            return datetime(*entry.published_parsed[:6])
        except (TypeError, ValueError):
            return None
    return None


def _fetch_article_body(url: str, timeout: float = 6.0) -> str:
    """기사 페이지를 내려받아 본문 텍스트를 추출한다.

    언론사마다 DOM 구조가 달라 완벽하게 뽑기는 어렵지만, 일반적인
    <article>, <div id="articleBody">, <div class="article-body"> 등을 훑어
    텍스트를 합친다. 실패 시 빈 문자열을 돌려준다.
    """
    try:
        resp = requests.get(
            url,
            timeout=timeout,
            headers={"User-Agent": "Mozilla/5.0 (card-news bot)"},
        )
        resp.raise_for_status()
    except requests.RequestException:
        return ""

    soup = BeautifulSoup(resp.text, "html.parser")

    selectors = [
        "article",
        "#articleBody",
        "#article-view-content-div",
        ".article-body",
        ".article_body",
        ".news_body",
        ".view_con",
    ]
    for sel in selectors:
        node = soup.select_one(sel)
        if node:
            text = node.get_text(" ", strip=True)
            if len(text) > 200:
                return text

    # fallback: <p> 태그들을 합친다
    paragraphs = [p.get_text(" ", strip=True) for p in soup.find_all("p")]
    return "\n".join(p for p in paragraphs if len(p) > 20)


def fetch_news(
    rss_url: str = RSS_URL,
    limit: int = NEWS_COUNT,
    enrich_body: bool = True,
) -> List[NewsItem]:
    """RSS 에서 최신 뉴스 ``limit`` 건을 ``NewsItem`` 리스트로 반환한다."""
    feed = feedparser.parse(rss_url)
    source_name = (
        getattr(feed.feed, "title", None) or "경제뉴스"
    ).strip()

    items: List[NewsItem] = []
    for entry in feed.entries[:limit]:
        title = _strip_html(getattr(entry, "title", ""))
        link = getattr(entry, "link", "")
        if not title or not link:
            continue

        summary = _strip_html(getattr(entry, "summary", ""))
        published = _parse_published(entry)

        body = ""
        if enrich_body:
            body = _fetch_article_body(link)

        items.append(
            NewsItem(
                title=title,
                link=link,
                summary=summary,
                source=source_name,
                published=published,
                body=body,
            )
        )
    return items
