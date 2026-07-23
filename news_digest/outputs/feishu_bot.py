"""Feishu/Lark output plugin - sends digest as card + Excel file."""

import os
import json
import logging
from typing import Dict, List

import requests

from news_digest.outputs.base import BaseOutput
from news_digest.utils.time_utils import now_cst

logger = logging.getLogger(__name__)

FEISHU_TOKEN_URL = "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal"
FEISHU_FILE_URL = "https://open.feishu.cn/open-apis/im/v1/files"
FEISHU_MSG_URL = "https://open.feishu.cn/open-apis/im/v1/messages"


class FeishuOutput(BaseOutput):
    output_id = "feishu"
    name = "Feishu Bot"

    def emit(self, report) -> bool:
        app_id = os.environ.get("FEISHU_APP_ID", "")
        app_secret = os.environ.get("FEISHU_APP_SECRET", "")
        receive_id = os.environ.get("FEISHU_RECEIVE_ID", "")
        receive_type = os.environ.get("FEISHU_RECEIVE_TYPE", "open_id")

        if not all([app_id, app_secret, receive_id]):
            logger.warning("Feishu: credentials not configured, skipping")
            return False

        # 1. Get token
        token = self._get_token(app_id, app_secret)
        if not token:
            return False

        headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

        # 2. Upload Excel file
        file_key = None
        if report.output_path and os.path.exists(report.output_path):
            file_key = self._upload_file(report.output_path, token)
            if not file_key:
                logger.warning("Feishu: file upload failed, will send card only")

        # 3. Send card message
        card_sent = self._send_card(headers, receive_id, receive_type, report)
        if not card_sent:
            return False

        # 4. Send file (if uploaded)
        if file_key:
            self._send_file(headers, receive_id, receive_type, file_key)

        logger.info(f"Feishu: digest sent to {receive_id}")
        return True

    def _get_token(self, app_id: str, app_secret: str) -> str:
        try:
            resp = requests.post(
                FEISHU_TOKEN_URL,
                json={"app_id": app_id, "app_secret": app_secret},
                timeout=10,
            )
            data = resp.json()
            if data.get("code") == 0:
                return data["tenant_access_token"]
            logger.error(f"Feishu token failed: {data}")
        except Exception as e:
            logger.error(f"Feishu token error: {e}")
        return ""

    def _upload_file(self, filepath: str, token: str) -> str:
        try:
            filename = os.path.basename(filepath)
            with open(filepath, "rb") as f:
                file_content = f.read()
            resp = requests.post(
                FEISHU_FILE_URL,
                headers={"Authorization": f"Bearer {token}"},
                data={"file_type": "xlsx", "file_name": filename},
                files={"file": (filename, file_content,
                        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
                timeout=30,
            )
            data = resp.json()
            if data.get("code") == 0:
                return data["data"]["file_key"]
            logger.error(f"Feishu upload failed: {data}")
        except Exception as e:
            logger.error(f"Feishu upload error: {e}")
        return ""

    def _send_card(self, headers: dict, receive_id: str, receive_type: str, report) -> bool:
        date_str = report.date or ""
        platform_lines = "\n".join(
            f"▪ **{p}**：{c} 条" for p, c in sorted(report.platform_stats.items(), key=lambda x: -x[1])
        )
        card = {
            "config": {"wide_screen_mode": True},
            "header": {
                "title": {"tag": "plain_text", "content": f"📰 {report.topic_title} — {date_str}"},
                "template": "blue",
            },
            "elements": [
                {"tag": "markdown", "content": f"**共 {report.total_items} 条，覆盖 {len(report.platform_stats)} 个平台**"},
                {"tag": "markdown", "content": platform_lines},
                {"tag": "hr"},
                {"tag": "markdown", "content": "📎 详细内容请查看下方 Excel 文件 ⬇️"},
                {"tag": "note", "elements": [{"tag": "plain_text",
                    "content": f"{now_cst().strftime('%Y-%m-%d %H:%M')}  自动生成"}]},
            ],
        }
        body = {
            "receive_id": receive_id,
            "msg_type": "interactive",
            "content": json.dumps(card, ensure_ascii=False),
        }
        try:
            resp = requests.post(
                f"{FEISHU_MSG_URL}?receive_id_type={receive_type}",
                headers=headers, json=body, timeout=15,
            )
            data = resp.json()
            if data.get("code") == 0:
                logger.info("Feishu: card sent")
                return True
            logger.error(f"Feishu card failed: {data}")
        except Exception as e:
            logger.error(f"Feishu card error: {e}")
        return False

    def _send_file(self, headers: dict, receive_id: str, receive_type: str, file_key: str):
        body = {
            "receive_id": receive_id,
            "msg_type": "file",
            "content": json.dumps({"file_key": file_key}),
        }
        try:
            resp = requests.post(
                f"{FEISHU_MSG_URL}?receive_id_type={receive_type}",
                headers=headers, json=body, timeout=15,
            )
            data = resp.json()
            if data.get("code") == 0:
                logger.info("Feishu: file sent")
            else:
                logger.error(f"Feishu file failed: {data}")
        except Exception as e:
            logger.error(f"Feishu file error: {e}")
