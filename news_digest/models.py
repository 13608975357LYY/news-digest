"""Data models for news items and digest results."""

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class NewsItem:
    """A single news item from any source."""
    title: str
    url: str
    platform: str           # e.g. "GitHub", "36氪", "Reddit r/MachineLearning"
    description: str = ""
    keywords: str = ""       # comma-separated matched keywords
    published_at: str = ""   # ISO-ish date string
    popularity: int = 0      # stars / score / votes
    raw_metadata: dict = field(default_factory=dict)


@dataclass
class SourceResult:
    """Result from a single news source fetch."""
    source_id: str
    items: List[NewsItem]
    errors: List[str]
    fetch_duration_ms: float


@dataclass
class DigestReport:
    """Complete digest report ready for output."""
    date: str
    topic_title: str
    total_items: int
    platform_stats: dict    # {platform_name: count}
    items: List[NewsItem]
    output_path: str = ""


@dataclass
class TopicConfig:
    """Configuration for a single topic."""
    name: str
    keywords: List[str] = field(default_factory=list)
    patterns: List[str] = field(default_factory=list)
    exclude: List[str] = field(default_factory=list)
