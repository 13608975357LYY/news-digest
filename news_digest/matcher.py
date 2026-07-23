"""Keyword matching engine - the core topic-agnostic abstraction.

Replaces the hardcoded AI_KEYWORDS set. Reads keywords from config
and matches against text using compiled regex for performance.
"""

import re
import logging
from typing import List, Set

logger = logging.getLogger(__name__)


class KeywordMatcher:
    """Config-driven text keyword matcher.

    Supports:
    - Case-insensitive substring matching
    - Regex patterns
    - Negative keywords (exclusion)
    - Chinese + English mixed content
    """

    def __init__(self, keywords: List[str], patterns: List[str] = None,
                 excludes: List[str] = None, min_title_length: int = 6):
        self.keywords = keywords
        self.patterns = patterns or []
        self.excludes = [e.lower() for e in (excludes or [])]
        self.min_title_length = min_title_length

        # Compile keyword regex for fast matching
        self._kw_regex = None
        self._compile_keywords()

    def _compile_keywords(self):
        """Build a compiled regex alternation from all keywords."""
        all_terms = list(self.keywords) + list(self.patterns)
        if not all_terms:
            self._kw_regex = None
            return
        # Escape regex special chars for literal keywords, keep patterns as-is
        escaped = []
        for term in all_terms:
            if any(c in term for c in r".*+?[](){}^$|\/"):
                # Looks like a regex pattern, use as-is
                escaped.append(term)
            else:
                escaped.append(re.escape(term))
        try:
            self._kw_regex = re.compile(
                "|".join(escaped), re.IGNORECASE
            )
        except re.error as e:
            logger.warning(f"Invalid keyword regex: {e}")
            self._kw_regex = None

    def match(self, text: str) -> List[str]:
        """Return list of matched keywords found in text, or empty list."""
        if not text or len(text.strip()) < self.min_title_length:
            return []

        text_lower = text.lower()

        # Step 1: Check exclusions first
        for exc in self.excludes:
            if exc and exc in text_lower:
                return []

        # Step 2: If no compiled regex, do simple substring matching
        if self._kw_regex is None:
            matched = []
            for kw in self.keywords:
                if kw.lower() in text_lower:
                    matched.append(kw)
            return matched

        # Step 3: Find all unique keyword matches
        found = set()
        for match in self._kw_regex.finditer(text):
            raw = match.group()
            # Find the best matching keyword (longest match)
            best = raw
            for kw in self.keywords:
                if kw.lower() in raw.lower() or raw.lower() in kw.lower():
                    if len(kw) > len(best):
                        best = kw
            found.add(best)

        return list(found)[:12]  # max 12 keywords per item

    def match_any(self, text: str) -> bool:
        """Fast check: does text match ANY keyword?"""
        if not text:
            return False
        text_lower = text.lower()
        for exc in self.excludes:
            if exc and exc in text_lower:
                return False
        if self._kw_regex:
            return bool(self._kw_regex.search(text))
        for kw in self.keywords:
            if kw.lower() in text_lower:
                return True
        return False

    def has_keywords(self) -> bool:
        """Check if any keywords are configured."""
        return bool(self.keywords or self.patterns)
