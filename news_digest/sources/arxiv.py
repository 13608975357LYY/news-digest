"""arXiv source - OAI-PMH API for latest papers."""

import logging
import xml.etree.ElementTree as ET
from typing import Dict, List

from news_digest.sources.base import BaseSource
from news_digest.utils.time_utils import today_str

logger = logging.getLogger(__name__)

DEFAULT_CATEGORIES = ["cs.AI", "cs.CL", "cs.CV", "cs.LG"]


class ArxivSource(BaseSource):
    source_id = "arxiv"
    name = "arXiv"

    def fetch(self) -> List[Dict]:
        results = []
        categories = self.config.get("categories", DEFAULT_CATEGORIES)
        query = "+OR+".join(f"cat:{c}" for c in categories)
        base_url = "http://export.arxiv.org/api/query"
        params = {
            "search_query": query,
            "sortBy": "submittedDate",
            "sortOrder": "descending",
            "max_results": self.max_items,
        }

        resp = self.http.get(base_url, params=params, timeout=20)
        if not resp:
            return results

        try:
            root = ET.fromstring(resp.text)
            ns = {"atom": "http://www.w3.org/2005/Atom"}
            for entry in root.findall("atom:entry", ns):
                title_el = entry.find("atom:title", ns)
                link_el = entry.find("atom:id", ns)
                summary_el = entry.find("atom:summary", ns)
                published_el = entry.find("atom:published", ns)
                authors = entry.findall("atom:author/atom:name", ns)
                cat_els = entry.findall("atom:category", ns)

                title = title_el.text.strip().replace("\n", " ") if title_el is not None else ""
                link = link_el.text.strip() if link_el is not None else ""
                summary = summary_el.text.strip()[:300] if summary_el is not None else ""
                pub_time = published_el.text.strip()[:10] if published_el is not None else ""
                author_names = [a.text for a in authors[:3] if a.text]
                categories_text = " ".join(c.get("term", "") for c in cat_els)

                full_text = f"{title} {categories_text}"
                if not self._matches(full_text):
                    continue

                results.append(self._make_item(
                    title=title,
                    url=link,
                    description=f"👤{', '.join(author_names)} | {summary[:120]}...",
                    published_at=pub_time or today_str(),
                    popularity=0,
                ))
        except Exception as e:
            logger.error(f"arXiv parse error: {e}")

        logger.info(f"arXiv: {len(results)} papers")
        return results[:self.max_items]
