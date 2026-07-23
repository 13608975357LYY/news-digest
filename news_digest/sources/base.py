"""Abstract base class for news source plugins.

Every source must:
1. Subclass BaseSource
2. Set `source_id` and `name` class attributes
3. Implement `fetch()` returning a list of NewsItem dicts
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Optional
import logging
import re

logger = logging.getLogger(__name__)


class BaseSource(ABC):
    """Abstract news source plugin."""

    source_id: str = ""   # Unique key, matches config.yaml sources.<source_id>
    name: str = ""        # Display name

    def __init__(self, config: Dict, matcher, http_client):
        """
        Args:
            config: Source-specific config dict from config.yaml
            matcher: KeywordMatcher instance for topic filtering
            http_client: HttpClient instance for HTTP requests
        """
        self.config = config
        self.matcher = matcher
        self.http = http_client
        self._pre_filter = None
        pre_regex = config.get("pre_filter_regex", "")
        if pre_regex:
            try:
                self._pre_filter = re.compile(pre_regex, re.IGNORECASE)
            except re.error:
                logger.warning(f"[{self.source_id}] Invalid pre_filter_regex, ignoring")

    @abstractmethod
    def fetch(self) -> List[Dict]:
        """Fetch news items from this source.

        Returns:
            List of dicts with: title, url, platform, description, keywords,
            published_at, popularity
        """
        ...

    @property
    def enabled(self) -> bool:
        return self.config.get("enabled", True)

    @property
    def max_items(self) -> int:
        return self.config.get("max_items", 25)

    def _matches(self, text: str) -> bool:
        """Check if text passes pre-filter AND keyword matcher."""
        if len(text.strip()) < 6:
            return False
        if self._pre_filter and not self._pre_filter.search(text):
            return False
        if self.matcher.has_keywords() and not self.matcher.match_any(text):
            return False
        return True

    def _make_item(self, title: str, url: str, platform: str = "",
                   description: str = "", keywords: str = "",
                   published_at: str = "", popularity: int = 0,
                   **extra) -> Dict:
        """Create a standardized news item dict."""
        if not platform:
            platform = self.name
        return {
            "title": title,
            "url": url,
            "platform": platform,
            "description": description,
            "keywords": keywords or self._get_keywords(f"{title} {description}"),
            "published_at": published_at,
            "popularity": popularity,
            **extra,
        }

    def _get_keywords(self, text: str) -> str:
        """Extract keywords from text using the matcher."""
        matched = self.matcher.match(text)
        return ", ".join(matched)
