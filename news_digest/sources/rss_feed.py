"""Generic RSS feed source - one plugin for any RSS/Atom feed.

Config example:
  rss_feeds:
    enabled: true
    feeds:
      - name: "36氪"
        url: "https://36kr.com/feed"
        max_items: 25
"""

import logging
import re
from typing import Dict, List
import feedparser

from news_digest.sources.base import BaseSource
from news_digest.utils.time_utils import today_str
from news_digest.utils.text import clean_html

logger = logging.getLogger(__name__)


class RSSFeedSource(BaseSource):
    """Generic RSS feed reader. Configure feeds in config.yaml."""

    source_id = "rss_feeds"
    name = "RSS Feeds"

    def _should_skip(self, text: str) -> bool:
        """Check if item matches topics. Only filter when keywords are configured."""
        return not self._matches(text)

    def fetch(self) -> List[Dict]:
        feeds = self.config.get("feeds", [])
        if not feeds:
            logger.info("RSS: No feeds configured")
            return []

        results = []
        for feed_cfg in feeds:
            feed_name = feed_cfg.get("name", "RSS")
            feed_url = feed_cfg.get("url", "")
            max_per = feed_cfg.get("max_items", self.max_items)
            pre_filter = feed_cfg.get("pre_filter_regex", "")

            if not feed_url:
                continue

            # Build optional pre-filter regex for this feed
            pre_re = None
            if pre_filter:
                try:
                    pre_re = re.compile(pre_filter, re.IGNORECASE)
                except re.error:
                    pass

            try:
                resp = self.http.get(feed_url)
                if not resp:
                    logger.debug(f"RSS [{feed_name}]: unreachable")
                    continue

                feed = feedparser.parse(resp.text)
                count = 0
                for entry in feed.entries:
                    if count >= max_per:
                        break
                    title = entry.get("title", "")
                    link = entry.get("link", "")
                    summary = entry.get("summary", entry.get("description", ""))
                    summary_clean = clean_html(summary, 150)
                    published = entry.get("published", entry.get("updated", today_str()))

                    full_text = f"{title} {summary_clean}"
                    # Apply feed-level pre-filter
                    if pre_re and not pre_re.search(full_text):
                        continue
                    if self._should_skip(full_text):
                        continue

                    results.append(self._make_item(
                        title=title,
                        url=link,
                        platform=feed_name,
                        description=summary_clean,
                        published_at=published[:16] if published else today_str(),
                        popularity=0,
                    ))
                    count += 1
                logger.info(f"RSS [{feed_name}]: {count} items")
            except Exception as e:
                logger.warning(f"RSS [{feed_name}] error: {e}")
                continue

        return results[:self.max_items]
