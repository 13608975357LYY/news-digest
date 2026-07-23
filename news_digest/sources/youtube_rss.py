"""YouTube RSS source - fetches latest videos from configured channels."""

import logging
from typing import Dict, List
import feedparser

from news_digest.sources.base import BaseSource
from news_digest.utils.time_utils import today_str

logger = logging.getLogger(__name__)

DEFAULT_CHANNELS = [
    {"name": "Two Minute Papers", "channel_id": "UCbfYPyITQ-7l4upoX8nvctg"},
    {"name": "Yannic Kilcher", "channel_id": "UCZHmQk67mSJgfCCTn7xBfew"},
    {"name": "Robert Miles (AI Safety)", "channel_id": "UCLB7AzTwc6VFZrBsO2ucBMg"},
]


class YouTubeSource(BaseSource):
    source_id = "youtube"
    name = "YouTube"

    def fetch(self) -> List[Dict]:
        channels = self.config.get("channels", DEFAULT_CHANNELS)
        max_per_channel = self.config.get("max_videos_per_channel", 5)
        results = []

        for ch in channels:
            ch_name = ch.get("name", "YouTube")
            ch_id = ch.get("channel_id", "")
            if not ch_id:
                continue
            try:
                url = f"https://www.youtube.com/feeds/videos.xml?channel_id={ch_id}"
                resp = self.http.get(url)
                if not resp:
                    continue
                feed = feedparser.parse(resp.text)
                count = 0
                for entry in feed.entries:
                    if count >= max_per_channel:
                        break
                    title = entry.get("title", "")
                    link = entry.get("link", "")
                    summary = entry.get("summary", "")
                    published = entry.get("published", "")

                    if not self._matches(f"{title} {summary}"):
                        continue

                    results.append(self._make_item(
                        title=f"📺 {title}",
                        url=link,
                        platform=f"YouTube/{ch_name}",
                        description=f"频道: {ch_name}",
                        published_at=published[:16] if published else today_str(),
                        popularity=0,
                    ))
                    count += 1
            except Exception as e:
                logger.warning(f"YouTube [{ch_name}] error: {e}")
                continue

        logger.info(f"YouTube: {len(results)} videos")
        return results[:self.max_items]
