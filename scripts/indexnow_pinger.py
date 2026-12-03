#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
indexnow_pinger.py — IndexNow 自动收录推送器（直通 Bing / ChatGPT Search / Yandex）
特点：
1. 支持 GitHub Pages 子目录部署（显式声明 keyLocation = {base_url}/{key}.txt）。
2. 提交前先用真实 HTTP GET 校验公网 keyLocation 是否已返回 200 且内容匹配，未上线前诚实跳过，拒绝假闭环。
"""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List

BASE_DIR = Path(__file__).resolve().parent.parent
AFFILIATES_PATH = BASE_DIR / "config" / "affiliates.json"
INDEXNOW_ENDPOINT = "https://api.indexnow.org/indexnow"


def verify_key_live(key_url: str, expected_key: str, timeout: int = 10) -> bool:
    try:
        req = urllib.request.Request(key_url, headers={"User-Agent": "OutboundLedger-IndexNowCheck/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read(256).decode("utf-8", errors="ignore").strip()
            return resp.status == 200 and body == expected_key
    except Exception:
        return False


def ping_indexnow(urls: List[str]) -> Dict[str, Any]:
    if not urls:
        return {"status": "skipped_empty", "submitted_count": 0}

    aff = json.loads(AFFILIATES_PATH.read_text(encoding="utf-8"))
    meta = aff["site_meta"]
    base_url = meta["base_url"].rstrip("/")
    key = meta["indexnow_key"]
    parsed = urllib.parse.urlparse(base_url)
    host = parsed.netloc
    key_location = f"{base_url}/{key}.txt"

    if not verify_key_live(key_location, key):
        return {
            "status": "deferred_until_key_live",
            "key_location": key_location,
            "submitted_count": 0,
        }

    payload = {
        "host": host,
        "key": key,
        "keyLocation": key_location,
        "urlList": urls,
    }
    data_bytes = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        INDEXNOW_ENDPOINT,
        data=data_bytes,
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            code = int(resp.status)
            return {
                "status": "accepted" if code in (200, 202) else f"http_{code}",
                "http_code": code,
                "key_location": key_location,
                "submitted_count": len(urls),
            }
    except urllib.error.HTTPError as exc:
        return {
            "status": f"http_error_{exc.code}",
            "http_code": int(exc.code),
            "key_location": key_location,
            "submitted_count": 0,
        }
    except Exception as exc:
        return {
            "status": f"network_error:{type(exc).__name__}",
            "key_location": key_location,
            "submitted_count": 0,
        }


if __name__ == "__main__":
    aff = json.loads(AFFILIATES_PATH.read_text(encoding="utf-8"))
    base = aff["site_meta"]["base_url"].rstrip("/")
    urls_to_ping = [f"{base}/", f"{base}/methodology/"]
    kw_path = BASE_DIR / "config" / "keywords_queue.json"
    if kw_path.exists():
        queue = json.loads(kw_path.read_text(encoding="utf-8"))
        for item in queue:
            if item.get("status") == "published":
                urls_to_ping.append(f"{base}/compare/{item['slug']}/")
    print(json.dumps(ping_indexnow(urls_to_ping), ensure_ascii=False))
