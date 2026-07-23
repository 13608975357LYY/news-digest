"""HTTP utilities with proxy, retry, and timeout support."""

import logging
import time
from typing import Optional, Dict
import requests

logger = logging.getLogger(__name__)

DEFAULT_TIMEOUT = 15
DEFAULT_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/126.0.0.0 Safari/537.36"
)


class HttpClient:
    """HTTP client with proxy and retry support."""

    def __init__(
        self,
        proxy: Optional[Dict[str, str]] = None,
        timeout: int = DEFAULT_TIMEOUT,
        user_agent: str = DEFAULT_UA,
        retry_count: int = 1,
        retry_delay: float = 2.0,
    ):
        self.proxy = proxy
        self.timeout = timeout
        self.user_agent = user_agent
        self.retry_count = retry_count
        self.retry_delay = retry_delay
        self._session = requests.Session()
        self._rate_limiters: Dict[str, float] = {}  # domain -> next_allowed_time

    def _get_headers(self) -> dict:
        return {"User-Agent": self.user_agent}

    def _wait_rate_limit(self, url: str):
        """Simple per-domain rate limiting."""
        from urllib.parse import urlparse
        domain = urlparse(url).netloc
        if domain in self._rate_limiters:
            wait = self._rate_limiters[domain] - time.time()
            if wait > 0:
                time.sleep(wait)

    def _set_rate_limit(self, url: str, delay: float = 0.5):
        from urllib.parse import urlparse
        domain = urlparse(url).netloc
        self._rate_limiters[domain] = time.time() + delay

    def get(self, url: str, **kwargs) -> Optional[requests.Response]:
        """GET with retry, timeout, proxy, and rate limiting."""
        kwargs.setdefault("timeout", self.timeout)
        kwargs.setdefault("headers", self._get_headers())
        if self.proxy:
            kwargs.setdefault("proxies", self.proxy)

        last_error = None
        for attempt in range(self.retry_count + 1):
            try:
                self._wait_rate_limit(url)
                resp = self._session.get(url, **kwargs)
                self._set_rate_limit(url)
                resp.raise_for_status()
                return resp
            except requests.exceptions.Timeout:
                logger.debug(f"Timeout (attempt {attempt+1}): {url[:100]}")
                last_error = "timeout"
            except requests.exceptions.ConnectionError:
                logger.debug(f"Connection failed: {url[:100]}")
                last_error = "connection"
                break  # no point retrying connection errors
            except requests.exceptions.HTTPError as e:
                logger.debug(f"HTTP {e.response.status_code}: {url[:100]}")
                last_error = f"http_{e.response.status_code}"
                if e.response.status_code in (429, 503):
                    time.sleep(self.retry_delay * (attempt + 1))
                    continue
                break
            except Exception as e:
                logger.debug(f"Request error: {e}")
                last_error = str(e)
                break

            if attempt < self.retry_count:
                time.sleep(self.retry_delay)

        logger.info(f"Source unreachable ({last_error}): {url[:80]}")
        return None

    def post(self, url: str, **kwargs) -> Optional[requests.Response]:
        """POST request."""
        kwargs.setdefault("timeout", self.timeout)
        kwargs.setdefault("headers", self._get_headers())
        if self.proxy:
            kwargs.setdefault("proxies", self.proxy)
        try:
            return self._session.post(url, **kwargs)
        except Exception as e:
            logger.error(f"POST failed: {e}")
            return None
