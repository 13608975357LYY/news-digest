"""Reddit source - JSON API for multiple subreddits."""

import logging
from datetime import datetime, timezone
from typing import Dict, List

from news_digest.sources.base import BaseSource
from news_digest.utils.time_utils import CST

logger = logging.getLogger(__name__)

DEFAULT_SUBREDDITS = ["artificial", "MachineLearning", "LocalLLaMA", "singularity"]


class RedditSource(BaseSource):
    source_id = "reddit"
    name = "Reddit"

    def fetch(self) -> List[Dict]:
        # Quick connectivity test
        quick = self.http.get(
            "https://www.reddit.com/r/artificial/hot.json?limit=1",
            timeout=5,
        )
        if not quick:
            logger.info("Reddit unreachable, skipping.")
            return []

        subreddits = self.config.get("subreddits", DEFAULT_SUBREDDITS)
        max_per = self.config.get("max_items_per_sub", 10)
        results = []

        for sub in subreddits:
            try:
                url = f"https://www.reddit.com/r/{sub}/hot.json?limit={max_per}"
                resp = self.http.get(url, timeout=8)
                if not resp:
                    continue
                data = resp.json()
                for post in data.get("data", {}).get("children", []):
                    pdata = post["data"]
                    title = pdata.get("title", "")
                    permalink = "https://www.reddit.com" + pdata.get("permalink", "")
                    score = pdata.get("score", 0)
                    created = datetime.fromtimestamp(
                        pdata.get("created_utc", 0), tz=timezone.utc
                    ).astimezone(CST).strftime("%Y-%m-%d %H:%M")
                    flair = pdata.get("link_flair_text", "")

                    results.append(self._make_item(
                        title=title,
                        url=permalink,
                        platform=f"Reddit r/{sub}",
                        description=f"{flair} | 💬{pdata.get('num_comments', 0)}",
                        published_at=created,
                        popularity=score,
                    ))
            except Exception as e:
                logger.warning(f"Reddit r/{sub} error: {e}")
                continue

        results.sort(key=lambda x: x["popularity"], reverse=True)
        logger.info(f"Reddit: {len(results)} posts")
        return results[:self.max_items]
