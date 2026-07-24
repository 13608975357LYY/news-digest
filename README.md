<p align="center">
  <h1 align="center">📰 News Digest</h1>
  <p align="center">
    <strong>Config-driven daily news digests on any topic</strong>
    <br />
    Excel reports + Feishu/Lark bot · 8+ sources (incl. 小红书) · zero code changes
  </p>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.10+-blue.svg" alt="Python">
  <img src="https://img.shields.io/badge/license-MIT-green.svg" alt="License">
  <img src="https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey.svg" alt="Platform">
  <img src="https://img.shields.io/badge/sources-7+-orange.svg" alt="Sources">
</p>

---

## 🤖 Use with Claude Code (Zero Setup!)

**Just copy this file → paste to Claude → done.**

1. Open [`claude-skill.md`](claude-skill.md) in this repo
2. Copy the entire content
3. Paste it into Claude Code
4. Say: *"Generate today's AI news digest"*

Claude will auto-install everything, ask your topic, and generate the report.

> 💡 No Python? No problem. Claude handles all the setup.

---

## 📖 Table of Contents

- [What is News Digest?](#-what-is-news-digest)
- [Quick Start](#-quick-start)
- [How It Works](#-how-it-works)
- [Configuration Guide](#-configuration-guide)
- [News Sources](#-news-sources)
- [Output Plugins](#-output-plugins)
- [Feishu/Lark Bot Setup](#-feishulark-bot-setup)
- [CLI Reference](#-cli-reference)
- [Customization](#-customization)
- [Scheduling](#-scheduling)
- [Project Structure](#-project-structure)
- [FAQ](#-faq)
- [Contributing](#-contributing)
- [License](#-license)

---

## 🤔 What is News Digest?

**News Digest** is a Python tool that automatically collects trending news from multiple platforms, filters them by your chosen topics, and delivers a formatted daily report as:

- 📊 **Excel spreadsheet** with clickable links, keyword tags, and platform colors
- 🤖 **Feishu/Lark message** (card summary + attached Excel file)

### Use Cases

| Scenario | How to Configure |
|----------|-----------------|
| Track AI/ML news | Use the built-in AI keyword preset |
| Monitor finance & stocks | Replace keywords with "Bitcoin", "S&P 500", etc. |
| Follow gaming industry | Keywords like "Nintendo", "PlayStation", "Unreal Engine" |
| Multi-topic monitoring | Add multiple topic groups in `config.yaml` |

### Key Features

- 🔧 **Zero code changes** — everything controlled via `config.yaml`
- 🌍 **8+ integrated sources** — GitHub, Hacker News, Reddit, arXiv, RSS, YouTube, Google News, 小红书
- 🔌 **Plugin architecture** — add custom sources/outputs in minutes
- 🌐 **Proxy support** — built-in HTTP proxy for region-blocked sources
- 📦 **Minimal deps** — `requests`, `beautifulsoup4`, `openpyxl`, `feedparser`, `pyyaml`
- 🪶 **Lightweight** — single CLI script, no database, no server

---

## 🚀 Quick Start

### Prerequisites

- **Python 3.10+** ([download](https://www.python.org/downloads/))
- **pip** (included with Python)

### 3-Step Setup

```bash
# 1. Clone the repo
git clone https://github.com/YOUR_USERNAME/news-digest.git
cd news-digest

# 2. Run setup (installs deps, creates config + .env templates)
# Windows:
setup.bat
# Mac/Linux:
bash setup.sh

# 3. Run!
python main.py
```

Open `output/NewsDigest_YYYY-MM-DD.xlsx` — your first digest is ready! 🎉

### Want Feishu notifications?

Edit `.env` with your Feishu credentials → set `outputs.feishu.enabled: true` in `config.yaml` → run again.

See [Feishu Setup](#-feishulark-bot-setup) for the full guide.

---

## 🏗 How It Works

```
┌─────────────┐     ┌──────────────────┐     ┌──────────────┐
│ config.yaml │────▶│   DigestEngine   │────▶│  output/     │
│ (your rules)│     │                  │     │  .xlsx file  │
└─────────────┘     │  1. Read config  │     └──────────────┘
                    │  2. Fetch sources │
┌─────────────┐     │  3. Match keywords│     ┌──────────────┐
│   .env      │────▶│  4. Deduplicate   │────▶│  Feishu      │
│ (secrets)   │     │  5. Dispatch      │     │  Card+File   │
└─────────────┘     └──────────────────┘     └──────────────┘
```

1. **Load config** — reads your topics, keywords, and source settings from `config.yaml`
2. **Fetch sources** — each enabled source plugin scrapes its platform
3. **Match keywords** — the `KeywordMatcher` filters items by your keyword list
4. **Deduplicate** — near-duplicate titles are removed across sources
5. **Dispatch** — the report is sent to all enabled output plugins

---

## ⚙️ Configuration Guide

### Minimal Example (finance topic)

```yaml
# config.yaml
topic_title: "Finance Daily"

topics:
  - name: "Markets"
    keywords:
      - "Bitcoin"
      - "Ethereum"
      - "stock market"
      - "S&P 500"
      - "Nasdaq"
      - "Federal Reserve"
      - "interest rate"

sources:
  hackernews:
    enabled: false    # disable tech sources
  github:
    enabled: false
  reddit:
    enabled: true
    subreddits:
      - "stocks"
      - "investing"
      - "CryptoCurrency"
  rss_feeds:
    enabled: true
    feeds:
      - name: "Reuters"
        url: "https://www.reuters.com/feed"
      - name: "CNBC"
        url: "https://www.cnbc.com/id/100003114/device/rss/rss.html"

outputs:
  excel:
    enabled: true
    output_dir: "./output"
  console:
    enabled: true
```

### Full Configuration Reference

See [`templates/config.example.yaml`](templates/config.example.yaml) for every option with comments.

| Section | Description |
|---------|-------------|
| `topic_title` | Display name in Excel title row and Feishu card |
| `topics[].keywords` | List of keywords to match (case-insensitive, supports Chinese) |
| `topics[].patterns` | Optional regex patterns for advanced matching |
| `topics[].exclude` | Negative keywords — items containing these are skipped |
| `sources.<id>.enabled` | Toggle each source on/off |
| `sources.<id>.max_items` | Max items to fetch from that source |
| `outputs.<id>.enabled` | Toggle each output on/off |
| `proxy.enabled` | Enable HTTP proxy for blocked sources |
| `scraping` | Timeout, retry, rate limit settings |
| `filtering` | Age filter, title length minimum, dedup toggle |

---

## 📡 News Sources

| Source | ID | Type | Best For | Proxy Needed? |
|--------|-----|------|----------|---------------|
| **GitHub Trending** | `github` | HTML scrape | Open-source projects | No |
| **Hacker News** | `hackernews` | Firebase API | Tech startup news | Sometimes |
| **Reddit** | `reddit` | JSON API | Community discussions | Yes (China) |
| **arXiv** | `arxiv` | OAI-PMH API | Academic papers | No |
| **RSS Feeds** | `rss_feeds` | RSS/Atom | News sites, blogs | Depends |
| **YouTube** | `youtube` | RSS per channel | Video content | Yes (China) |
| **Google News** | `google_news` | RSS search | Aggregated news | Yes (China) |
| **小红书** | `xiaohongshu` | Puppeteer/API | 社交媒体热点 | Node.js required |

### RSS Feeds — the most flexible source

You can add **any** RSS/Atom feed without writing code. Just add an entry:

```yaml
sources:
  rss_feeds:
    enabled: true
    feeds:
      - name: "TechCrunch"
        url: "https://techcrunch.com/feed/"
        max_items: 15
      - name: "Hacker News RSS"
        url: "https://hnrss.org/frontpage"
        max_items: 20
      # Any RSS feed works!
```

### Reddit — configure subreddits

```yaml
sources:
  reddit:
    enabled: true
    subreddits:
      - "python"
      - "MachineLearning"
      - "webdev"
    max_items_per_sub: 15
```

### YouTube — configure channels

```yaml
sources:
  youtube:
    enabled: true
    channels:
      - name: "Fireship"
        channel_id: "UC2Xd-TjJ68aLqgR6eYB5o5Q"
    max_videos_per_channel: 5
```

### 小红书 (Xiaohongshu) — search trending posts

Requires **Node.js >= 18** (for Puppeteer-based scraping). Your cookies are saved locally after first login.

```yaml
sources:
  xiaohongshu:
    enabled: true
    max_items: 20
    page_size: 20
    max_pages: 2
    keywords:
      - "AI工具"
      - "大模型"
      - "AI绘画"
```

**First run**: A Chrome window opens for Xiaohongshu login (scan QR code). Cookies are saved to `xhs_cookies.json` and reused automatically. Subsequent runs are headless — no login needed.

> 💡 Xiaohongshu returns likes, collects, comments, and shares for each post — great for tracking hot topics!

---

## 📤 Output Plugins

### Excel Report

Generates a professionally formatted `.xlsx` file with:
- Title row with report name and date
- Statistics summary row
- Auto-filter enabled columns: #, Platform, Title, Link (clickable), Keywords, Time, Popularity
- Platform-specific color coding
- Frozen header row
- High-popularity items highlighted in red

### Feishu/Lark Bot

Sends two messages:
1. **Interactive card** — summary stats with per-platform breakdown
2. **File message** — the Excel file attached directly

### Console

Prints a summary table to stdout — always enabled, no config needed.

---

## 🤖 Feishu/Lark Bot Setup

### Step 1: Create a Feishu App (3 min)

1. Go to [Feishu Open Platform](https://open.feishu.cn/app)
2. Click **"Create Custom App"** (创建企业自建应用)
3. Name: `News Digest`, upload any icon
4. Left sidebar → **"App Features"** → **"Bot"** → Turn ON
5. Left sidebar → **"Permission Management"** → Search and add:
   - `im:message` — Send messages
   - `im:resource` — Upload files
6. Left sidebar → **"Version Management & Release"** → Create version → Publish
7. Approve the release in your Feishu app

### Step 2: Get Credentials

- Left sidebar → **"Credentials & Basic Info"** → Copy **App ID** & **App Secret**
- Open Feishu → Settings → Personal Info → Scroll down → Copy **User ID** (`ou_xxx`)

### Step 3: Fill in `.env`

```bash
FEISHU_APP_ID=cli_xxxxxxxxxxxx
FEISHU_APP_SECRET=xxxxxxxxxxxxxxxxxx
FEISHU_RECEIVE_ID=ou_xxxxxxxxxxxxx
FEISHU_RECEIVE_TYPE=open_id
```

### Step 4: Enable in config + Test

```yaml
# config.yaml
outputs:
  feishu:
    enabled: true
```

```bash
python main.py --test-feishu
# Should send a test card to your Feishu ✓
```

### Troubleshooting

| Error Code | Problem | Solution |
|-----------|---------|----------|
| `230006` | Bot not activated | Go to App Features → Bot → Enable |
| `230002` | Bot not in chat | Send a message to the bot in Feishu first |
| `99991672` | Missing permission | Add the permission in Permission Management |
| `232010` | Invalid receive_id | Check your open_id in Feishu settings |

---

## 🖥 CLI Reference

```bash
# Basic usage
python main.py                                    # Run with config.yaml
python main.py --config my_finance.yaml           # Custom config file
python main.py --log-level DEBUG                  # Verbose logging

# Feishu
python main.py --test-feishu                      # Test Feishu connectivity
python main.py --setup                            # Interactive setup wizard

# Help
python main.py --help
```

---

## 🎨 Customization

### Adding a Custom News Source

Create a file in `news_digest/sources/`:

```python
# my_source.py
from news_digest.sources.base import BaseSource

class MyCustomSource(BaseSource):
    source_id = "my_source"
    name = "My Source"

    def fetch(self):
        results = []
        resp = self.http.get("https://my-api.com/news")
        for item in resp.json():
            title = item["title"]
            # Use self._matches() for keyword filtering
            if not self._matches(f"{title} {item.get('desc', '')}"):
                continue
            results.append(self._make_item(
                title=title,
                url=item["url"],
                description=item.get("desc", ""),
            ))
        return results[:self.max_items]
```

Then register it in `news_digest/sources/__init__.py` and add its config in `config.yaml`.

### Adding a Custom Output

Create a file in `news_digest/outputs/`:

```python
# slack_bot.py
from news_digest.outputs.base import BaseOutput

class SlackOutput(BaseOutput):
    output_id = "slack"
    name = "Slack Bot"

    def emit(self, report) -> bool:
        # Post to Slack webhook
        import requests
        webhook = os.environ.get("SLACK_WEBHOOK_URL")
        requests.post(webhook, json={"text": f"Daily digest: {report.total_items} items"})
        return True
```

### Changing Excel Appearance

Edit `news_digest/outputs/excel_report.py` — colors, fonts, column widths are all in the `PLATFORM_COLORS` dict and `_generate()` method.

---

## ⏰ Scheduling

### Windows (Task Scheduler)

```powershell
schtasks /Create /TN "NewsDigest" `
  /TR "python C:\path\to\news-digest\main.py" `
  /SC DAILY /ST 10:30
```

### Mac / Linux (cron)

```bash
crontab -e
# Add this line to run at 10:30 AM daily:
30 10 * * * cd /path/to/news-digest && python main.py >> digest.log 2>&1
```

### GitHub Actions (cloud)

```yaml
# .github/workflows/daily-digest.yml
name: Daily Digest
on:
  schedule:
    - cron: '30 2 * * *'  # 10:30 AM CST = 2:30 AM UTC
jobs:
  digest:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: '3.12' }
      - run: pip install -r requirements.txt
      - run: python main.py
      - uses: actions/upload-artifact@v4
        with:
          name: digest
          path: output/*.xlsx
```

---

## 🗂 Project Structure

```
news-digest/
│
├── main.py                     # CLI entry point
├── config.yaml                 # Your config (gitignored)
├── .env                        # Feishu secrets (gitignored)
├── requirements.txt            # Python dependencies
├── setup.bat / setup.sh        # One-click setup scripts
├── README.md                   # This file
├── .env.example                # Feishu credential template
├── .gitignore
│
├── news_digest/                # Core Python package
│   ├── __init__.py
│   ├── engine.py               # Orchestrator: sources → dedup → outputs
│   ├── config.py               # YAML config loader & validator
│   ├── matcher.py              # Generic keyword matching engine
│   ├── models.py               # Data models (NewsItem, DigestReport)
│   │
│   ├── sources/                # News source plugins
│   │   ├── __init__.py         # Source registry
│   │   ├── base.py             # Abstract BaseSource
│   │   ├── github_trending.py  # GitHub Trending scraper
│   │   ├── hackernews.py       # Hacker News API
│   │   ├── reddit.py           # Reddit JSON API
│   │   ├── arxiv.py            # arXiv OAI-PMH API
│   │   ├── rss_feed.py         # Generic RSS/Atom reader
│   │   ├── youtube_rss.py      # YouTube channel RSS
│   │   ├── google_news.py      # Google News RSS search
│   │   └── xiaohongshu.py      # 小红书 search scraper
│   │
│   ├── outputs/                # Output plugins
│   │   ├── __init__.py
│   │   ├── base.py             # Abstract BaseOutput
│   │   ├── excel_report.py     # Excel .xlsx generator
│   │   ├── feishu_bot.py       # Feishu/Lark messenger
│   │   └── console.py          # stdout summary
│   │
│   └── utils/                  # Shared utilities
│       ├── http.py             # HTTP client (proxy, retry, rate-limit)
│       ├── text.py             # Dedup & text normalization
│       └── time_utils.py       # CST timezone & date helpers
│
├── templates/
│   └── config.example.yaml     # Annotated config with all options
│
├── xhs_scraper/                # 小红书 Node.js scraper
│   └── search_xhs.js           # Puppeteer-based search helper
│
└── output/                     # Generated Excel reports
    └── .gitkeep
```

---

## ❓ FAQ

<details>
<summary><b>Can I track non-tech topics?</b></summary>
Yes! Replace keywords in <code>config.yaml</code> with anything — finance, sports, gaming, health, politics. The system is 100% topic-agnostic. See the <a href="#-configuration-guide">Configuration Guide</a> for examples.
</details>

<details>
<summary><b>Some sources return 0 results?</b></summary>
Three possible causes:
<ol>
  <li><b>Network block</b> — Reddit, YouTube, Google News are blocked in China. Enable <code>proxy.enabled: true</code> in config.yaml.</li>
  <li><b>Keywords too narrow</b> — Try broadening your keyword list.</li>
  <li><b>Rate limiting</b> — arXiv and GitHub have API rate limits. Reduce <code>max_items</code> or wait.</li>
</ol>
</details>

<details>
<summary><b>How do I add another RSS feed?</b></summary>
Add an entry under <code>sources.rss_feeds.feeds</code> in config.yaml:
<pre>
rss_feeds:
  enabled: true
  feeds:
    - name: "My Feed"
      url: "https://example.com/rss"
      max_items: 20
</pre>
No code changes needed — RSS is fully config-driven.
</details>

<details>
<summary><b>Is my Feishu secret safe?</b></summary>
<code>.env</code> is in <code>.gitignore</code> — it will never be committed to git. When sharing the repo, others use <code>.env.example</code> as a template.
</details>

<details>
<summary><b>Can I send to multiple Feishu recipients?</b></summary>
Currently one recipient per <code>.env</code>. For multi-recipient, set up a Feishu group chat and use its <code>chat_id</code> as <code>FEISHU_RECEIVE_ID</code> with <code>FEISHU_RECEIVE_TYPE=chat_id</code>.
</details>

<details>
<summary><b>Does it work on Mac/Linux?</b></summary>
Yes! All code is cross-platform. Use <code>bash setup.sh</code> instead of <code>setup.bat</code>.
</details>

---

## 🤝 Contributing

Contributions are welcome! Here's how:

1. **Add a news source** — see [Customization](#-customization) for the plugin API
2. **Add an output plugin** — Slack, DingTalk, Email, WeChat...
3. **Fix a bug** — open an issue first to discuss
4. **Improve docs** — translations, screenshots, examples

### Development

```bash
git clone https://github.com/YOUR_USERNAME/news-digest.git
cd news-digest
pip install -r requirements.txt
python main.py --log-level DEBUG
```

---

## 📄 License

MIT — see [LICENSE](LICENSE).

---

<p align="center">
  <sub>Built with ❤️ by <a href="https://github.com/YOUR_USERNAME">李玥莹</a> & <a href="https://claude.ai">Claude</a></sub>
</p>
