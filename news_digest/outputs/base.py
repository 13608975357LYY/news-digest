"""Abstract base class for output plugins."""

from abc import ABC, abstractmethod
from typing import Dict, List
import logging

logger = logging.getLogger(__name__)


class BaseOutput(ABC):
    """Abstract output plugin. Subclass for Excel, Feishu, Slack, etc."""

    output_id: str = ""
    name: str = ""

    def __init__(self, config: Dict):
        self.config = config

    @abstractmethod
    def emit(self, report) -> bool:
        """Output the digest report. Returns success."""
        ...

    @property
    def enabled(self) -> bool:
        return self.config.get("enabled", True)
