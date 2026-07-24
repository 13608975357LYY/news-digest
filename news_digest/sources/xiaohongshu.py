"""Xiaohongshu (小红书) source - scrapes search results via Puppeteer.

Requirements (only for this source):
    - Node.js >= 18
    - npm packages: puppeteer-core (auto-checked)

The source launches a headless Chrome browser, navigates to Xiaohongshu search,
and intercepts API responses via Chrome DevTools Protocol.

Cookies: On first run, a browser window opens for manual login. Cookies are saved
to `xhs_cookies.json` and reused for subsequent runs.
"""

import json
import logging
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Dict, List

from news_digest.sources.base import BaseSource

logger = logging.getLogger(__name__)

# Directory where the Node.js helper is located
_HELPER_DIR = Path(__file__).resolve().parent.parent.parent / "xhs_scraper"

_HELPER_SCRIPT = r"""
// Xiaohongshu scraper helper - called by Python source
const puppeteer = require("puppeteer-core");
const fs = require("fs");
const path = require("path");

const KEYWORD = process.argv[2] || "AI";
const PAGE_SIZE = parseInt(process.argv[3]) || 20;
const MAX_PAGES = parseInt(process.argv[4]) || 2;
const OUTPUT_FILE = process.argv[5] || "xhs_result.json";
const COOKIE_FILE = process.argv[6] || "xhs_cookies.json";
const CHROME_PATH = process.argv[7] || "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";

async function main() {
    // Load saved cookies if they exist
    let savedCookies = [];
    if (fs.existsSync(COOKIE_FILE)) {
        try {
            savedCookies = JSON.parse(fs.readFileSync(COOKIE_FILE, "utf-8"));
        } catch(e) {}
    }

    const browser = await puppeteer.launch({
        executablePath: CHROME_PATH,
        headless: savedCookies.length > 0 ? "new" : false,  // headless if we have cookies
        args: [
            "--no-first-run", "--no-default-browser-check",
            "--disable-blink-features=AutomationControlled",
            "--no-sandbox", "--disable-setuid-sandbox",
        ]
    });

    const page = await browser.newPage();
    await page.setViewport({ width: 1280, height: 900 });
    await page.evaluateOnNewDocument(() => {
        Object.defineProperty(navigator, 'webdriver', { get: () => false });
    });

    // Restore cookies if we have them
    if (savedCookies.length > 0) {
        await page.setCookie(...savedCookies);
        console.log("Restored " + savedCookies.length + " cookies");
    }

    // Setup CDP interception
    const cdp = await page.createCDPSession();
    await cdp.send('Network.enable');
    const apiResponses = [];
    cdp.on('Network.responseReceived', async (event) => {
        const url = event.response.url;
        if (url.includes('search/notes') || url.includes('search/note')) {
            try {
                const body = await cdp.send('Network.getResponseBody', { requestId: event.requestId });
                let data = body.body;
                if (typeof data === 'string') data = data.replace(/^\)\]\\}'/, '');
                apiResponses.push(JSON.parse(data));
            } catch(e) {}
        }
    });

    // Go to search page
    const searchUrl = "https://www.xiaohongshu.com/search_result?keyword=" + encodeURIComponent(KEYWORD) + "&source=web_search_result_notes";
    await page.goto(searchUrl, { waitUntil: 'networkidle2', timeout: 30000 });
    await new Promise(r => setTimeout(r, 3000));

    // Check login
    const needLogin = await page.evaluate(() => {
        return document.body.innerText.includes('手机号登录');
    });

    if (needLogin && savedCookies.length === 0) {
        console.log("LOGIN_REQUIRED");
        // Wait for manual login
        for (let i = 0; i < 60; i++) {
            await new Promise(r => setTimeout(r, 2000));
            const still = await page.evaluate(() => document.body.innerText.includes('手机号登录'));
            if (!still) {
                console.log("LOGIN_OK");
                break;
            }
        }
        // Save cookies
        const newCookies = await page.cookies();
        fs.writeFileSync(COOKIE_FILE, JSON.stringify(newCookies, null, 2), "utf-8");
        console.log("Cookies saved to " + COOKIE_FILE);
    }

    // Scroll to load more results
    for (let i = 0; i < MAX_PAGES * 3; i++) {
        await page.evaluate(() => window.scrollBy(0, 1000));
        await new Promise(r => setTimeout(r, 1500));
    }

    await browser.close();

    // Merge results
    const allItems = [];
    const seen = new Set();
    for (const resp of apiResponses) {
        const items = resp?.data?.items || [];
        for (const item of items) {
            if (!seen.has(item.id)) {
                seen.add(item.id);
                allItems.push(item);
            }
        }
    }

    // Format output
    const output = [];
    for (const item of allItems) {
        const card = item.note_card || {};
        const info = card.interact_info || {};
        const user = card.user || {};
        output.push({
            title: card.display_title || '',
            url: "https://www.xiaohongshu.com/explore/" + (item.id || ''),
            author: user.nickname || user.nick_name || '',
            type: card.type === 'video' ? 'video' : 'image',
            likes: parseInt(info.liked_count) || 0,
            collects: parseInt(info.collected_count) || 0,
            comments: parseInt(info.comment_count) || 0,
            shares: parseInt(info.shared_count) || 0,
            published: (card.corner_tag_info || []).find(t => t.type === 'publish_time')?.text || '',
        });
    }

    fs.writeFileSync(OUTPUT_FILE, JSON.stringify(output, null, 2), "utf-8");
    console.log("RESULT_COUNT:" + output.length);
    console.log("DONE");
}

main().catch(e => { console.error(e.message); process.exit(1); });
"""


class XiaohongshuSource(BaseSource):
    """Scrape Xiaohongshu search results."""

    source_id = "xiaohongshu"
    name = "Xiaohongshu"

    def __init__(self, config, matcher, http_client):
        super().__init__(config, matcher, http_client)
        self._helper_path = _HELPER_DIR / "search_xhs.js"
        self._cookie_path = _HELPER_DIR / "xhs_cookies.json"
        self._output_path = _HELPER_DIR / "xhs_result.json"
        self._ensure_helper()

    def _ensure_helper(self):
        """Ensure the Node.js helper script exists."""
        _HELPER_DIR.mkdir(parents=True, exist_ok=True)
        if not self._helper_path.exists():
            self._helper_path.write_text(_HELPER_SCRIPT, encoding="utf-8")
            logger.info(f"XHS helper script created at {self._helper_path}")

    @property
    def chrome_path(self) -> str:
        """Find Chrome executable path."""
        paths = self.config.get("chrome_path", "")
        if paths and os.path.exists(paths):
            return paths

        # Platform-specific defaults
        if sys.platform == "win32":
            candidates = [
                "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
                "C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe",
                os.path.expandvars("%LOCALAPPDATA%\\Google\\Chrome\\Application\\chrome.exe"),
            ]
        elif sys.platform == "darwin":
            candidates = [
                "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            ]
        else:  # Linux
            candidates = [
                "/usr/bin/google-chrome",
                "/usr/bin/chromium-browser",
                "/usr/bin/chromium",
            ]

        for p in candidates:
            if os.path.exists(p):
                return p
        return "google-chrome"  # hope it's in PATH

    @property
    def node_path(self) -> str:
        """Find Node.js executable."""
        node = self.config.get("node_path", "node")
        return node

    def _check_node(self) -> bool:
        """Check if Node.js is available."""
        try:
            result = subprocess.run(
                [self.node_path, "--version"],
                capture_output=True, text=True, timeout=10
            )
            return result.returncode == 0
        except Exception:
            return False

    def fetch(self) -> List[Dict]:
        """Fetch Xiaohongshu search results."""
        if not self._check_node():
            logger.warning("[xiaohongshu] Node.js not found. Install Node.js >= 18 to use this source.")
            logger.warning("[xiaohongshu] Download: https://nodejs.org/")
            return []

        # Get keywords from config or use matcher keywords
        keywords = self.config.get("keywords", [])
        if not keywords and self.matcher:
            # Use the first topic's keywords, joined
            all_kw = self.matcher.keywords if hasattr(self.matcher, 'keywords') else []
            keywords = all_kw[:5] if all_kw else ["AI"]

        keyword_str = " ".join(keywords) if isinstance(keywords, list) else str(keywords)
        page_size = self.config.get("page_size", 20)
        max_pages = self.config.get("max_pages", 2)

        all_results = []
        for keyword in keywords[:3]:  # Max 3 keyword groups per run
            kw = keyword.strip()
            if not kw:
                continue

            logger.info(f"[xiaohongshu] Searching: {kw}")

            try:
                result = subprocess.run(
                    [
                        self.node_path, str(self._helper_path),
                        kw,
                        str(page_size),
                        str(max_pages),
                        str(self._output_path),
                        str(self._cookie_path),
                        self.chrome_path,
                    ],
                    capture_output=True, text=True,
                    timeout=120,  # 2 minute timeout
                    cwd=str(_HELPER_DIR),
                )

                stdout = result.stdout or ""
                stderr = result.stderr or ""

                if "LOGIN_REQUIRED" in stdout:
                    logger.warning("[xiaohongshu] Browser opened for login. Please log in to Xiaohongshu.")
                    logger.warning("[xiaohongshu] After login, cookies are saved for future runs.")

                if stderr and "Error" in stderr:
                    logger.warning(f"[xiaohongshu] Node stderr: {stderr[:200]}")

                # Parse the output file
                if self._output_path.exists():
                    try:
                        data = json.loads(self._output_path.read_text(encoding="utf-8"))
                        logger.info(f"[xiaohongshu] [{kw}]: {len(data)} results")
                        all_results.extend(data)
                    except json.JSONDecodeError as e:
                        logger.warning(f"[xiaohongshu] Failed to parse output: {e}")

            except subprocess.TimeoutExpired:
                logger.warning(f"[xiaohongshu] Timeout for keyword: {kw}")
            except Exception as e:
                logger.error(f"[xiaohongshu] Error for '{kw}': {e}")

        # Convert to standard news item format
        items = []
        for r in all_results:
            title = r.get("title", "")
            if not title or not self._matches(title):
                continue

            author = r.get("author", "")
            note_type = r.get("type", "image")
            likes = r.get("likes", 0)
            collects = r.get("collects", 0)
            comments = r.get("comments", 0)
            shares = r.get("shares", 0)
            popularity = likes + collects + comments + shares

            description = (
                f"小红书{'视频' if note_type == 'video' else '图文'} | "
                f"作者: {author} | "
                f"👍{likes} ⭐{collects} 💬{comments}"
            )

            items.append(self._make_item(
                title=title,
                url=r.get("url", ""),
                platform="Xiaohongshu",
                description=description,
                published_at=r.get("published", ""),
                popularity=popularity,
                likes=likes,
                collects=collects,
                comments=comments,
                shares=shares,
                author=author,
                type=note_type,
            ))

        # Sort by popularity descending and limit
        items.sort(key=lambda x: x.get("popularity", 0), reverse=True)
        return items[:self.max_items]
