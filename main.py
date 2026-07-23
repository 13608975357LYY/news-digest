#!/usr/bin/env python3
"""News Digest - Config-driven daily news digests on any topic.

Usage:
    python main.py                        # Run with config.yaml
    python main.py --config my_topic.yaml  # Custom config
    python main.py --test-feishu           # Test Feishu connection
    python main.py --setup                 # Interactive setup wizard
"""

import sys
import os
import logging

# Ensure the package is importable
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from news_digest.config import load_config
from news_digest.engine import DigestEngine


def setup_logging(level: str = "INFO"):
    """Configure logging for both file and console."""
    if sys.platform == "win32":
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[
            logging.FileHandler("digest.log", encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
    )


def cmd_test_feishu():
    """Test Feishu connectivity."""
    print("Testing Feishu connection...")
    app_id = os.environ.get("FEISHU_APP_ID", "")
    app_secret = os.environ.get("FEISHU_APP_SECRET", "")
    receive_id = os.environ.get("FEISHU_RECEIVE_ID", "")
    if not all([app_id, app_secret, receive_id]):
        print("[FAIL] Feishu credentials not found in .env file")
        print("Please create .env with FEISHU_APP_ID, FEISHU_APP_SECRET, FEISHU_RECEIVE_ID")
        return

    import requests, json
    resp = requests.post(
        "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal",
        json={"app_id": app_id, "app_secret": app_secret},
        timeout=10,
    )
    data = resp.json()
    if data.get("code") != 0:
        print(f"[FAIL] Token error: {data}")
        return
    token = data["tenant_access_token"]

    card = {
        "config": {"wide_screen_mode": True},
        "header": {"title": {"tag": "plain_text", "content": "News Digest Test"}, "template": "blue"},
        "elements": [
            {"tag": "markdown", "content": "**Connection successful!**\n\nYour Feishu bot is configured correctly."},
        ],
    }
    body = {
        "receive_id": receive_id,
        "msg_type": "interactive",
        "content": json.dumps(card, ensure_ascii=False),
    }
    receive_type = os.environ.get("FEISHU_RECEIVE_TYPE", "open_id")
    resp2 = requests.post(
        f"https://open.feishu.cn/open-apis/im/v1/messages?receive_id_type={receive_type}",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        json=body, timeout=10,
    )
    result = resp2.json()
    if result.get("code") == 0:
        print("[OK] Test message sent! Check your Feishu.")
    else:
        print(f"[FAIL] {result.get('msg')} (code={result.get('code')})")


def cmd_setup():
    """Interactive setup wizard."""
    print("=" * 50)
    print("  News Digest - Setup Wizard")
    print("=" * 50)
    print()

    # Check config
    if os.path.exists("config.yaml"):
        print("[OK] config.yaml exists")
    elif os.path.exists("templates/config.example.yaml"):
        import shutil
        shutil.copy("templates/config.example.yaml", "config.yaml")
        print("[OK] config.yaml created from template")
        print("     Edit it to set your topics and keywords")
    else:
        print("[WARN] No config template found, will use defaults")

    # Check .env
    if os.path.exists(".env"):
        print("[OK] .env exists")
    else:
        print()
        print(">>> Feishu Setup <<<")
        print("To receive digests in Feishu, create a .env file:")
        print()
        print("FEISHU_APP_ID=cli_xxxx")
        print("FEISHU_APP_SECRET=xxxx")
        print("FEISHU_RECEIVE_ID=ou_xxxx")
        print("FEISHU_RECEIVE_TYPE=open_id")
        print()
        app_id = input("Feishu App ID (or press Enter to skip): ").strip()
        if app_id:
            app_secret = input("Feishu App Secret: ").strip()
            receive_id = input("Feishu Receive ID (open_id): ").strip()
            with open(".env", "w", encoding="utf-8") as f:
                f.write(f"FEISHU_APP_ID={app_id}\n")
                f.write(f"FEISHU_APP_SECRET={app_secret}\n")
                f.write(f"FEISHU_RECEIVE_ID={receive_id}\n")
                f.write("FEISHU_RECEIVE_TYPE=open_id\n")
            print("[OK] .env created!")
            print("Run 'python main.py --test-feishu' to verify.")

    print()
    print("Setup complete! Run: python main.py")


def main():
    """Main entry point."""
    import argparse
    parser = argparse.ArgumentParser(description="News Digest - Config-driven daily news digests")
    parser.add_argument("--config", default="config.yaml", help="Path to config YAML file")
    parser.add_argument("--test-feishu", action="store_true", help="Test Feishu connection")
    parser.add_argument("--setup", action="store_true", help="Interactive setup wizard")
    parser.add_argument("--log-level", default="INFO", help="Logging level")
    args = parser.parse_args()

    setup_logging(args.log_level)
    logger = logging.getLogger(__name__)

    if args.test_feishu:
        cmd_test_feishu()
        return

    if args.setup:
        cmd_setup()
        return

    logger.info("News Digest starting...")
    config = load_config(args.config)
    engine = DigestEngine(config)
    report = engine.run()

    if report.total_items == 0:
        logger.warning("No items collected. Check your network or keywords.")
        sys.exit(1)

    sys.exit(0)


if __name__ == "__main__":
    main()
