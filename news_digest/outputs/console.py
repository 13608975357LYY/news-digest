"""Console output plugin - prints summary to stdout."""

import logging
from news_digest.outputs.base import BaseOutput

logger = logging.getLogger(__name__)


class ConsoleOutput(BaseOutput):
    output_id = "console"
    name = "Console"

    def emit(self, report) -> bool:
        print(f"\n{'='*60}")
        print(f"  {report.topic_title} — {report.date}")
        print(f"  Total: {report.total_items} items, {len(report.platform_stats)} platforms")
        print(f"{'='*60}")
        for platform, count in sorted(report.platform_stats.items(), key=lambda x: -x[1]):
            print(f"  {platform:.<40s} {count:>4d} 条")
        print(f"{'='*60}")
        if report.output_path:
            print(f"  Saved: {report.output_path}")
        print()
        return True
