from __future__ import annotations
"""RSS feed fetcher for weibo/zhihu/douyin hot trends via RSSHub."""
import logging
from typing import Any

logger = logging.getLogger(__name__)

DEFAULT_SOURCES = [
    "https://rsshub.app/weibo/search/hot",
    "https://rsshub.app/zhihu/hot",
]


async def fetch_rss(sources: list[str] | None = None) -> list[dict[str, Any]]:
    """Fetch RSS feeds, return list of {title, source} items."""
    urls = sources or DEFAULT_SOURCES
    items: list[dict] = []
    try:
        import httpx

        async with httpx.AsyncClient(timeout=15.0) as client:
            for url in urls:
                try:
                    resp = await client.get(url, follow_redirects=True)
                    if resp.status_code != 200:
                        logger.warning("rss_fetch_failed", extra={"url": url, "status": resp.status_code})
                        continue
                    content = resp.text
                    items.extend(_parse_rss(content, url))
                    logger.info("rss_fetched", extra={"url": url, "items": len(items)})
                except Exception as e:
                    logger.warning("rss_fetch_error", extra={"url": url, "error": str(e)})
    except ImportError:
        logger.warning("httpx_not_available")
    return items


def _parse_rss(xml_content: str, source_url: str) -> list[dict]:
    """Simple XML extraction of <title> elements from RSS."""
    import re

    source_name = "rss"
    if "weibo" in source_url:
        source_name = "rss_weibo"
    elif "zhihu" in source_url:
        source_name = "rss_zhihu"
    elif "douyin" in source_url:
        source_name = "rss_douyin"

    titles = re.findall(r"<title>(?:\<!\[CDATA\[)?(.*?)(?:\]\]>)?</title>", xml_content, re.DOTALL)
    return [{"title": t.strip(), "source": source_name} for t in titles if t.strip() and t.strip() != "RSSHub"]
