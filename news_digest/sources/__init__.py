"""Source registry - discovers news source plugins."""

from news_digest.sources.base import BaseSource
from news_digest.sources.github_trending import GitHubTrendingSource
from news_digest.sources.hackernews import HackerNewsSource
from news_digest.sources.reddit import RedditSource
from news_digest.sources.arxiv import ArxivSource
from news_digest.sources.rss_feed import RSSFeedSource
from news_digest.sources.youtube_rss import YouTubeSource
from news_digest.sources.google_news import GoogleNewsSource
from news_digest.sources.xiaohongshu import XiaohongshuSource

ALL_SOURCES = [
    GitHubTrendingSource,
    HackerNewsSource,
    RedditSource,
    ArxivSource,
    RSSFeedSource,
    YouTubeSource,
    GoogleNewsSource,
    XiaohongshuSource,
]


def get_source_class(source_id: str):
    """Find a source class by its source_id."""
    for cls in ALL_SOURCES:
        if cls.source_id == source_id:
            return cls
    return None
