"""Digest engine - orchestrates sources, deduplicates, dispatches to outputs."""

import time
import logging
from typing import Dict, List

from news_digest.config import AppConfig
from news_digest.matcher import KeywordMatcher
from news_digest.models import NewsItem, DigestReport
from news_digest.utils.http import HttpClient
from news_digest.utils.text import deduplicate
from news_digest.utils.time_utils import today_str, is_too_old
from news_digest.sources import ALL_SOURCES
from news_digest.outputs.excel_report import ExcelOutput
from news_digest.outputs.feishu_bot import FeishuOutput
from news_digest.outputs.console import ConsoleOutput

logger = logging.getLogger(__name__)


class DigestEngine:
    """Orchestrates the full pipeline: sources → dedup → outputs."""

    def __init__(self, config: AppConfig):
        self.config = config
        self.http = HttpClient(
            proxy=config.proxy if config.proxy.get("http") else None,
            timeout=config.scraping.request_timeout,
            user_agent=config.scraping.user_agent,
            retry_count=config.scraping.retry_count,
            retry_delay=config.scraping.retry_delay,
        )
        self.matcher = KeywordMatcher(
            keywords=config.all_keywords,
            patterns=[p for t in config.topics for p in t.patterns],
            excludes=config.all_excludes,
            min_title_length=config.filtering.min_title_length,
        )
        self._sources = []
        self._outputs = []

    def run(self) -> DigestReport:
        """Execute the full digest pipeline."""
        logger.info("=" * 60)
        logger.info(f"News Digest starting: {self.config.topic_title}")
        logger.info("=" * 60)

        # 1. Collect from all enabled sources
        all_items = self._collect()
        logger.info(f"Collected: {len(all_items)} items (before dedup)")

        # 2. Deduplicate
        if self.config.filtering.deduplication:
            all_items = deduplicate(all_items)
            logger.info(f"After dedup: {len(all_items)} items")

        # 3. Filter by age
        max_age = self.config.filtering.max_age_days
        all_items = [i for i in all_items if not is_too_old(i.get("published_at", ""), max_age)]
        logger.info(f"After age filter ({max_age}d): {len(all_items)} items")

        # 4. Platform stats
        platform_stats: Dict[str, int] = {}
        for item in all_items:
            p = item.get("platform", "Unknown")
            platform_stats[p] = platform_stats.get(p, 0) + 1

        # 5. Build report
        report = DigestReport(
            date=today_str(),
            topic_title=self.config.topic_title,
            total_items=len(all_items),
            platform_stats=platform_stats,
            items=all_items,
        )

        # 6. Dispatch to outputs
        for output in self._get_outputs():
            try:
                if output.enabled:
                    logger.info(f"Output [{output.output_id}]...")
                    output.emit(report)
            except Exception as e:
                logger.error(f"Output [{output.output_id}] failed: {e}")

        logger.info("=" * 60)
        logger.info("Digest complete!")
        return report

    def _collect(self) -> List[Dict]:
        """Collect news from all enabled sources."""
        all_items = []
        for source_cls in ALL_SOURCES:
            source_id = source_cls.source_id
            if not self.config.source_enabled(source_id):
                logger.info(f"[{source_id}] Disabled, skipping")
                continue

            source_cfg = self.config.get_source_cfg(source_id)
            try:
                logger.info(f"[{source_id}] Fetching...")
                t0 = time.time()
                source = source_cls(source_cfg, self.matcher, self.http)
                items = source.fetch()
                elapsed = time.time() - t0
                logger.info(f"[{source_id}] {len(items)} items ({elapsed:.1f}s)")
                all_items.extend(items)
            except Exception as e:
                logger.error(f"[{source_id}] Error: {e}")

        return all_items

    def _get_outputs(self) -> List:
        """Get enabled output instances."""
        outputs = []
        if self.config.output_enabled("excel"):
            outputs.append(ExcelOutput(self.config.outputs.get("excel", type("", (), {"enabled": True})()).config))
        if self.config.output_enabled("feishu"):
            outputs.append(FeishuOutput(self.config.outputs.get("feishu", type("", (), {"enabled": False})()).config))
        if self.config.output_enabled("console"):
            outputs.append(ConsoleOutput({}))
        return outputs

    def _output_enabled(self, out_id: str) -> bool:
        return self.config.outputs.get(out_id, type("", (), {"enabled": False})()).enabled
