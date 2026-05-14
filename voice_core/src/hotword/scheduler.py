from __future__ import annotations
"""RSS collection scheduler with configurable interval."""
import asyncio
import logging

from voice_core.src.config.system_config import get as config_get
from voice_core.src.hotword.keyword_extractor import extract_keywords
from voice_core.src.hotword.rss_fetcher import fetch_rss
from voice_core.src.storage.hotword_repo import add_hotword, evict_if_needed

logger = logging.getLogger(__name__)


class RSSScheduler:
    def __init__(self) -> None:
        self._task: asyncio.Task | None = None

    async def start(self) -> None:
        interval_str = config_get("rss_collection_interval") or "60"
        interval_min = int(interval_str)
        self._task = asyncio.create_task(self._loop(interval_min))
        logger.info("rss_scheduler_started", extra={"interval_min": interval_min})

    async def stop(self) -> None:
        if self._task:
            self._task.cancel()

    async def _loop(self, interval_min: int) -> None:
        while True:
            await self._collect()
            await asyncio.sleep(interval_min * 60)

    async def _collect(self) -> None:
        enabled = config_get("rss_collection_enabled") or "true"
        if enabled.lower() != "true":
            return
        try:
            items = await fetch_rss()
            if not items:
                return
            keywords = extract_keywords(items)
            added = 0
            for kw in keywords:
                if add_hotword(text=kw, weight=0.7, source="rss_weibo"):
                    added += 1
            evicted = evict_if_needed()
            logger.info("rss_collection_done", extra={"keywords": len(keywords), "added": added, "evicted": evicted})
        except Exception as e:
            logger.error("rss_collection_error", extra={"error": str(e)})
