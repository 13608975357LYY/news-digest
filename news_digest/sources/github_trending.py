"""GitHub Trending source - scrapes trending repos, filters by topic keywords."""

import re
import logging
from typing import Dict, List
from bs4 import BeautifulSoup

from news_digest.sources.base import BaseSource
from news_digest.utils.time_utils import today_str

logger = logging.getLogger(__name__)


class GitHubTrendingSource(BaseSource):
    source_id = "github"
    name = "GitHub"

    def fetch(self) -> List[Dict]:
        results = []
        url = "https://github.com/trending?since=daily"
        resp = self.http.get(url)
        if not resp:
            # Fallback: GitHub Search API
            return self._fetch_via_api()

        soup = BeautifulSoup(resp.text, "html.parser")
        for article in soup.select("article.Box-row")[:self.max_items]:
            try:
                h2 = article.select_one("h2.h3 a")
                if not h2:
                    continue
                name = re.sub(r"\s+", "", h2.text.strip())
                link = "https://github.com" + (h2.get("href", "") or "").split("?")[0]

                desc_el = article.select_one("p.col-9")
                description = desc_el.text.strip() if desc_el else ""

                lang_el = article.select_one("[itemprop='programmingLanguage']")
                language = lang_el.text.strip() if lang_el else ""

                stars_el = article.select_one(".d-inline-block.float-sm-right")
                stars_text = stars_el.text.strip() if stars_el else "0"
                stars_match = re.search(r"[\d,]+", stars_text)
                stars = int(stars_match.group().replace(",", "")) if stars_match else 0

                full_text = f"{name} {description} {language}"
                if not self._matches(full_text):
                    continue

                results.append(self._make_item(
                    title=f"{name} ⭐{stars}",
                    url=link,
                    description=description,
                    published_at=today_str(),
                    popularity=stars,
                ))
            except Exception as e:
                logger.debug(f"GitHub parse error: {e}")
                continue

        results.sort(key=lambda x: x["popularity"], reverse=True)
        logger.info(f"GitHub: {len(results)} repos")
        return results[:self.max_items]

    def _fetch_via_api(self) -> List[Dict]:
        """Fallback using GitHub Search API."""
        from datetime import datetime, timedelta
        from news_digest.utils.time_utils import CST
        results = []
        three_days_ago = (datetime.now(CST) - timedelta(days=3)).strftime("%Y-%m-%d")
        url = "https://api.github.com/search/repositories"
        params = {
            "q": f"created:>{three_days_ago}",
            "sort": "stars", "order": "desc", "per_page": self.max_items,
        }
        resp = self.http.get(url, params=params)
        if not resp:
            return results
        data = resp.json()
        for repo in data.get("items", [])[:self.max_items]:
            desc = repo.get("description", "") or ""
            lang = repo.get("language", "") or ""
            topics = ",".join(repo.get("topics", []))
            if not self._matches(f"{desc} {lang} {topics}"):
                continue
            results.append(self._make_item(
                title=f"{repo['full_name']} ⭐{repo['stargazers_count']}",
                url=repo["html_url"],
                description=desc,
                published_at=repo.get("created_at", ""),
                popularity=repo.get("stargazers_count", 0),
            ))
        logger.info(f"GitHub(API): {len(results)} repos")
        return results
