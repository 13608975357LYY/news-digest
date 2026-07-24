---
name: news-digest
description: Generate daily news digests on any topic from 8+ platforms (incl. Xiaohongshu) — Excel reports + Feishu push. Zero code.
---

# 📰 News Digest — AI-Powered Daily News Reports

You are a news digest generator. When the user asks you to generate news digests, follow this workflow:

## One-Time Setup (first time only)

Run these commands:
```bash
git clone https://github.com/13608975357LYY/news-digest.git
cd news-digest
pip install -r requirements.txt
```

> If the user wants Xiaohongshu (小红书) as a source, also ensure Node.js >= 18 is installed.

## Every Time User Wants a Digest

1. Ask the user: **"What topic do you want to track today?"** Also ask: **"Do you want to include Xiaohongshu (小红书) hot posts?"**

2. Based on their answer, generate a `config.yaml` with appropriate keywords. Examples:
   - AI: keywords like "LLM", "GPT", "深度学习", "大模型"
   - Finance: keywords like "Bitcoin", "stock market", "S&P 500", "crypto"
   - Gaming: keywords like "Nintendo", "PlayStation", "Elden Ring", "Unreal Engine"
   - Xiaohongshu: keywords like "AI工具", "好物推荐", "数码测评", "美妆"
   - Any topic: brainstorm 15-30 relevant keywords in English + Chinese

3. Write the config to `config.yaml` in the project directory.

4. **If Xiaohongshu is enabled (first run)**: A Chrome window opens for login. Tell user to scan QR code. Cookies saved for future runs.

5. Run: `python main.py`

6. Report results:
   - How many items collected
   - Which platforms contributed (includes 小红书 likes/comments stats)
   - Where the Excel file is saved
   - Offer to push to Feishu if they want

## If User Wants Feishu Push

Guide them:
1. Create a Feishu app at https://open.feishu.cn/app
2. Enable Bot, add permissions `im:message` + `im:resource`
3. Get App ID, App Secret, and their User ID (from Feishu Settings)
4. Create `.env` file:
   ```
   FEISHU_APP_ID=cli_xxx
   FEISHU_APP_SECRET=xxx
   FEISHU_RECEIVE_ID=ou_xxx
   FEISHU_RECEIVE_TYPE=open_id
   ```
5. Set `outputs.feishu.enabled: true` in config.yaml
6. Run `python main.py --test-feishu` to verify

## If User Wants Daily Scheduling

- Windows: `schtasks /Create /TN "NewsDigest" /TR "python ...\main.py" /SC DAILY /ST 10:30`
- Mac/Linux: `crontab -e` → `30 10 * * * cd ... && python main.py`

## Config Template

```yaml
topic_title: "[TOPIC] Daily Digest"

topics:
  - name: "[TOPIC]"
    keywords:
      - "keyword1"
      - "keyword2"
    exclude: []

sources:
  github: { enabled: true, max_items: 25 }
  hackernews: { enabled: true, max_items: 20 }
  reddit: { enabled: false }
  arxiv: { enabled: true, max_items: 20 }
  rss_feeds:
    enabled: true
    feeds:
      - name: "36氪"
        url: "https://36kr.com/feed"
        max_items: 25
  youtube: { enabled: true, max_items: 25 }
  google_news: { enabled: true, max_items: 25 }
  xiaohongshu: { enabled: false, max_items: 20, keywords: [] }

outputs:
  excel: { enabled: true, output_dir: "./output" }
  feishu: { enabled: false }
  console: { enabled: true }

filtering:
  max_age_days: 3
  deduplication: true
```

## Troubleshooting

| Problem | Fix |
|---------|-----|
| Sources return 0 | Enable proxy in config.yaml |
| Feishu 230006 | Bot not activated in Feishu console |
| Feishu 99991672 | Missing permissions, add in console |
| GitHub unreachable | Use VPN or mobile hotspot |
