"""Google News RSS source - configurable search queries."""

import logging
from typing import Dict, List
import feedparser

from news_digest.sources.base import BaseSource
from news_digest.utils.time_utils import today_str

logger = logging.getLogger(__name__)

DEFAULT_QUERIES = [
    {"query": "artificial intelligence", "language": "en", "region": "US"},
    {"query": "人工智能 AI 大模型", "language": "zh-CN", "region": "CN"},
]


class GoogleNewsSource(BaseSource):
    source_id = "google_news"
    name = "Google News"

    def fetch(self) -> List[Dict]:
        queries = self.config.get("queries", DEFAULT_QUERIES)
        max_per = self.config.get("max_items_per_query", 15)
        results = []

        for q in queries:
            query_text = q.get("query", "")
            lang = q.get("language", "en")
            region = q.get("region", "US")

            try:
                url = (
                    f"https://news.google.com/rss/search"
                    f"?q={query_text}&hl={lang}&gl={region}"
                    f"&ceid={region}:{lang}"
                )
                resp = self.http.get(url)
                if not resp:
                    continue
                feed = feedparser.parse(resp.text)
                count = 0
                for entry in feed.entries:
                    if count >= max_per:
                        break
                    title = entry.get("title", "")
                    link = entry.get("link", "")
                    published = entry.get("published", "")
                    source_name = entry.get("source", {}).get("title", "Google News")

                    if not self._matches(title):
                        continue

                    results.append(self._make_item(
                        title=title,
                        url=link,
                        platform=f"Google News ({source_name})",
                        description=f"来源: {source_name}",
                        published_at=published[:16] if published else today_str(),
                        popularity=0,
                    ))
                    count += 1
                logger.info(f"Google News [{query_text[:30]}]: {count} items")
            except Exception as e:
                logger.warning(f"Google News [{query_text[:30]}]: {e}")
                continue

        return results[:self.max_items]
