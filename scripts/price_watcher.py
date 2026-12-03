#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
price_watcher.py — 官方公开定价页 HTTP 存活与价格指纹巡检器（0 LLM Token）
职责：
1. 轮询 config/affiliates.json 中各 SaaS 官方 pricing_url。
2. 提取响应状态码、页面字节指纹与页面可见美元价格符号（如 $39, $47, $97），存入 SQLite 与快照文件。
3. 严禁伪造验证状态：遇到 Cloudflare 403 或超时如实记录 http_status，绝不冒充 200。
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import sqlite3
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List

BASE_DIR = Path(__file__).resolve().parent.parent
AFFILIATES_PATH = BASE_DIR / "config" / "affiliates.json"
SNAPSHOT_PATH = BASE_DIR / "config" / "price_snapshots.json"
DB_PATH = BASE_DIR / "db" / "autopilot.sqlite"

PRICE_REGEX = re.compile(r"\$\d{1,4}(?:\.\d{1,2})?")


def ensure_db(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS price_checks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            checked_at TEXT NOT NULL,
            tool_slug TEXT NOT NULL,
            pricing_url TEXT NOT NULL,
            http_status INTEGER NOT NULL,
            check_state TEXT NOT NULL,
            content_sha256 TEXT,
            detected_prices_json TEXT
        )
        """
    )
    conn.commit()


def probe_pricing_url(url: str, timeout: int = 12) -> Dict[str, Any]:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status = int(resp.status)
            raw = resp.read(350_000)
            text = raw.decode("utf-8", errors="ignore")
            sha = hashlib.sha256(raw).hexdigest()[:16]
            found = sorted(set(PRICE_REGEX.findall(text)))[:25]
            return {
                "http_status": status,
                "check_state": "live_http_200" if status == 200 else f"http_{status}",
                "content_sha256": sha,
                "detected_prices": found,
            }
    except urllib.error.HTTPError as exc:
        return {
            "http_status": int(exc.code),
            "check_state": f"waf_or_http_{exc.code}",
            "content_sha256": "",
            "detected_prices": [],
        }
    except Exception as exc:
        return {
            "http_status": 0,
            "check_state": f"network_err:{type(exc).__name__}",
            "content_sha256": "",
            "detected_prices": [],
        }


def run_price_watch() -> Dict[str, Any]:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    data = json.loads(AFFILIATES_PATH.read_text(encoding="utf-8"))
    tools: Dict[str, Any] = data.get("tools", {})
    now_iso = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    today_str = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")

    snapshots: Dict[str, Any] = {
        "updated_at_utc": now_iso,
        "updated_date": today_str,
        "tools": {},
    }

    conn = sqlite3.connect(DB_PATH)
    ensure_db(conn)

    live_ok = 0
    for slug, tool in tools.items():
        url = tool["pricing_url"]
        res = probe_pricing_url(url)
        if res["http_status"] == 200:
            live_ok += 1
        snapshots["tools"][slug] = {
            "pricing_url": url,
            "checked_at_utc": now_iso,
            **res,
        }
        conn.execute(
            """
            INSERT INTO price_checks (
                checked_at, tool_slug, pricing_url, http_status,
                check_state, content_sha256, detected_prices_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                now_iso,
                slug,
                url,
                res["http_status"],
                res["check_state"],
                res["content_sha256"],
                json.dumps(res["detected_prices"], ensure_ascii=False),
            ),
        )

    conn.commit()
    conn.close()

    SNAPSHOT_PATH.write_text(
        json.dumps(snapshots, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return {
        "checked_count": len(tools),
        "live_200_count": live_ok,
        "updated_at_utc": now_iso,
    }


if __name__ == "__main__":
    summary = run_price_watch()
    print(json.dumps(summary, ensure_ascii=False))
