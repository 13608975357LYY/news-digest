"""Hacker News source - Firebase API with topic filtering."""

import logging
from datetime import datetime, timezone
from typing import Dict, List

from news_digest.sources.base import BaseSource
from news_digest.utils.time_utils import CST

logger = logging.getLogger(__name__)


class HackerNewsSource(BaseSource):
    source_id = "hackernews"
    name = "Hacker News"

    def fetch(self) -> List[Dict]:
        results = []
        top_count = self.config.get("top_stories_count", 30)

        # Quick connectivity check
        resp = self.http.get(
            "https://hacker-news.firebaseio.com/v0/topstories.json",
            timeout=5,
        )
        if not resp:
            logger.info("Hacker News unreachable, skipping.")
            return results

        story_ids = resp.json()[:top_count]
        count = 0

        for sid in story_ids:
            if count >= self.max_items:
                break
            try:
                item_url = f"https://hacker-news.firebaseio.com/v0/item/{sid}.json"
                item_resp = self.http.get(item_url, timeout=5)
                if not item_resp:
                    continue
                item = item_resp.json()
                title = item.get("title", "")

                if not self._matches(title):
                    continue

                url = item.get("url", f"https://news.ycombinator.com/item?id={sid}")
                score = item.get("score", 0)
                hn_time = datetime.fromtimestamp(
                    item.get("time", 0), tz=timezone.utc
                ).astimezone(CST).strftime("%Y-%m-%d %H:%M")

                results.append(self._make_item(
                    title=title,
                    url=url,
                    description=f"Score: {score}, Comments: {item.get('descendants', 0)}",
                    published_at=hn_time,
                    popularity=score,
                ))
                count += 1
            except Exception as e:
                logger.debug(f"HN item error: {e}")
                continue

        logger.info(f"Hacker News: {len(results)} stories")
        return results
