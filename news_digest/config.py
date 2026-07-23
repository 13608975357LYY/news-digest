"""Configuration loader - reads config.yaml and .env, validates schema."""

import os
import logging
from pathlib import Path
from typing import List, Dict, Optional, Any
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)

# Try to import yaml, fall back with clear error
try:
    import yaml
except ImportError:
    yaml = None


@dataclass
class TopicCfg:
    name: str
    keywords: List[str] = field(default_factory=list)
    patterns: List[str] = field(default_factory=list)
    exclude: List[str] = field(default_factory=list)


@dataclass
class ScrapingCfg:
    request_timeout: int = 15
    user_agent: str = ""
    retry_count: int = 1
    retry_delay: float = 2.0
    rate_limit_delay: float = 0.5


@dataclass
class FilterCfg:
    max_age_days: int = 3
    min_title_length: int = 6
    deduplication: bool = True


@dataclass
class OutputCfg:
    enabled: bool = True
    config: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AppConfig:
    """Master configuration object."""
    topics: List[TopicCfg] = field(default_factory=list)
    sources: Dict[str, Dict] = field(default_factory=dict)
    outputs: Dict[str, OutputCfg] = field(default_factory=dict)
    proxy: Dict[str, str] = field(default_factory=dict)
    scraping: ScrapingCfg = field(default_factory=ScrapingCfg)
    filtering: FilterCfg = field(default_factory=FilterCfg)
    output_dir: str = "./output"
    topic_title: str = "News Digest"

    # Convenience
    def get_source_cfg(self, source_id: str) -> Dict:
        return self.sources.get(source_id, {})

    def source_enabled(self, source_id: str) -> bool:
        return self.sources.get(source_id, {}).get("enabled", True)

    def output_enabled(self, output_id: str) -> bool:
        out = self.outputs.get(output_id)
        return out.enabled if out else False

    @property
    def all_keywords(self) -> List[str]:
        """Flatten all topic keywords into a single list."""
        kws = []
        for t in self.topics:
            kws.extend(t.keywords)
        return list(dict.fromkeys(kws))  # deduplicate, preserve order

    @property
    def all_excludes(self) -> List[str]:
        """Flatten all topic exclude lists."""
        exs = []
        for t in self.topics:
            exs.extend(t.exclude)
        return list(dict.fromkeys(exs))


def load_config(config_path: str = "config.yaml", env_path: str = ".env") -> AppConfig:
    """Load and validate configuration from YAML and .env files."""
    # Load .env if exists
    if os.path.exists(env_path):
        _load_dotenv(env_path)

    # Determine config path (check cwd, then package directory)
    path = Path(config_path)
    if not path.exists():
        # Try relative to this file's package
        pkg_path = Path(__file__).parent.parent / config_path
        if pkg_path.exists():
            path = pkg_path
    if not path.exists():
        logger.warning(f"Config file not found: {config_path}, using defaults")
        return _default_config()

    if yaml is None:
        raise ImportError("PyYAML is required to parse config.yaml. Install: pip install pyyaml")

    with open(path, "r", encoding="utf-8") as f:
        raw = yaml.safe_load(f) or {}

    return _parse_config(raw)


def _load_dotenv(env_path: str):
    """Minimal .env loader (no python-dotenv dependency)."""
    if not os.path.exists(env_path):
        return
    with open(env_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            key, value = key.strip(), value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value


def _parse_config(raw: dict) -> AppConfig:
    """Parse raw YAML dict into validated AppConfig."""
    cfg = AppConfig()

    # Topics
    topics_raw = raw.get("topics", [])
    if isinstance(topics_raw, list):
        for t in topics_raw:
            if isinstance(t, dict):
                cfg.topics.append(TopicCfg(
                    name=t.get("name", ""),
                    keywords=t.get("keywords", []),
                    patterns=t.get("patterns", []),
                    exclude=t.get("exclude", []),
                ))
    if not cfg.topics:
        cfg.topics = [TopicCfg(name="General", keywords=["news", "update"])]

    # Sources
    cfg.sources = raw.get("sources", {})

    # Outputs
    outputs_raw = raw.get("outputs", {})
    for out_id, out_cfg in outputs_raw.items():
        if isinstance(out_cfg, dict):
            cfg.outputs[out_id] = OutputCfg(
                enabled=out_cfg.get("enabled", True),
                config=out_cfg,
            )

    # Ensure defaults
    cfg.outputs.setdefault("excel", OutputCfg(enabled=True, config={"output_dir": "./output"}))
    cfg.outputs.setdefault("console", OutputCfg(enabled=True))
    cfg.outputs.setdefault("feishu", OutputCfg(enabled=False))

    # Proxy
    proxy_raw = raw.get("proxy", {})
    if proxy_raw and proxy_raw.get("enabled"):
        cfg.proxy = {
            "http": proxy_raw.get("http", ""),
            "https": proxy_raw.get("https", ""),
        }

    # Scraping
    scraping_raw = raw.get("scraping", {})
    cfg.scraping = ScrapingCfg(
        request_timeout=scraping_raw.get("request_timeout", 15),
        user_agent=scraping_raw.get("user_agent", ""),
        retry_count=scraping_raw.get("retry_count", 1),
        retry_delay=scraping_raw.get("retry_delay", 2.0),
        rate_limit_delay=scraping_raw.get("rate_limit_delay", 0.5),
    )

    # Filtering
    filt_raw = raw.get("filtering", {})
    cfg.filtering = FilterCfg(
        max_age_days=filt_raw.get("max_age_days", 3),
        min_title_length=filt_raw.get("min_title_length", 6),
        deduplication=filt_raw.get("deduplication", True),
    )

    # Output
    output_raw = raw.get("output", {})
    cfg.output_dir = output_raw.get("dir", "./output")
    cfg.topic_title = raw.get("topic_title", "News Digest")

    return cfg


def _default_config() -> AppConfig:
    """Return a minimal default configuration."""
    cfg = AppConfig()
    cfg.topics = [TopicCfg(name="Technology", keywords=["AI", "tech", "software"])]
    cfg.sources = {
        "github": {"enabled": True, "max_items": 10},
        "rss_feeds": {"enabled": True, "feeds": []},
    }
    cfg.outputs = {
        "excel": OutputCfg(enabled=True),
        "console": OutputCfg(enabled=True),
        "feishu": OutputCfg(enabled=False),
    }
    return cfg
