"""Text utilities: deduplication, normalization."""

import re
from typing import List, Dict


def deduplicate(items: List[Dict], title_key: str = "title") -> List[Dict]:
    """Remove near-duplicate items by normalized title."""
    seen = set()
    result = []
    for item in items:
        title = item.get(title_key, "")
        # Normalize: remove whitespace, punctuation, lowercase
        norm = re.sub(r"\s+", "", title).lower()
        norm = re.sub(r"[^\w一-鿿]", "", norm)
        if norm and norm not in seen:
            seen.add(norm)
            result.append(item)
    return result


def clean_html(text: str, max_len: int = 200) -> str:
    """Strip HTML tags and truncate."""
    clean = re.sub(r"<[^>]+>", "", text or "")
    clean = re.sub(r"\s+", " ", clean).strip()
    if max_len and len(clean) > max_len:
        clean = clean[:max_len] + "..."
    return clean


def normalize_title(title: str) -> str:
    """Normalize a title for comparison."""
    t = re.sub(r"\s+", " ", title or "").strip()
    return t
