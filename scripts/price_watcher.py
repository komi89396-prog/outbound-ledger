#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
price_watcher.py — 官方公开定价页 HTTP 存活与基准费率对账巡检器（0 LLM Token）
职责：
1. 轮询 config/affiliates.json 中各 SaaS 官方 pricing_url。
2. 提取响应状态码、页面字节指纹与页面可见美元价格符号，并与本地基准价对账：
   - live_200_rate_matched: HTTP 200 且静态 HTML 中命中至少 1 个已知基准套餐价
   - live_200_csr_only:     HTTP 200 但页面由客户端 JS 渲染，静态未提取到价格数字（需定期人工抽检）
   - live_200_rate_drift:   HTTP 200 且提取到价格数字，但未命中已知基准价（疑似厂商改价告警）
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
from typing import Any, Dict, List, Set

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


def expected_price_tokens(tool: Dict[str, Any]) -> Set[str]:
    tokens: Set[str] = set()
    for t in tool.get("tiers", []):
        for key in ("monthly_usd", "annual_monthly_usd"):
            val = float(t[key])
            if val.is_integer():
                tokens.add(f"${int(val)}")
            else:
                tokens.add(f"${val:.2f}")
                tokens.add(f"${int(round(val))}")
    return tokens


def probe_pricing_url(url: str, expected_tokens: Set[str], timeout: int = 12) -> Dict[str, Any]:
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
            found = sorted(set(PRICE_REGEX.findall(text)))[:30]
            matched = sorted(set(found) & expected_tokens)
            if status != 200:
                state = f"http_{status}"
            elif not found:
                state = "live_200_csr_only"
            elif matched:
                state = "live_200_rate_matched"
            else:
                state = "live_200_rate_drift_check_needed"
            return {
                "http_status": status,
                "check_state": state,
                "content_sha256": sha,
                "detected_prices": found,
                "matched_baseline_prices": matched,
            }
    except urllib.error.HTTPError as exc:
        return {
            "http_status": int(exc.code),
            "check_state": f"waf_or_http_{exc.code}",
            "content_sha256": "",
            "detected_prices": [],
            "matched_baseline_prices": [],
        }
    except Exception as exc:
        return {
            "http_status": 0,
            "check_state": f"network_err:{type(exc).__name__}",
            "content_sha256": "",
            "detected_prices": [],
            "matched_baseline_prices": [],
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
    rate_matched = 0
    csr_only = 0
    for slug, tool in tools.items():
        url = tool["pricing_url"]
        exp = expected_price_tokens(tool)
        res = probe_pricing_url(url, exp)
        if res["http_status"] == 200:
            live_ok += 1
        if res["check_state"] == "live_200_rate_matched":
            rate_matched += 1
        elif res["check_state"] == "live_200_csr_only":
            csr_only += 1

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
        "static_rate_matched_count": rate_matched,
        "csr_dynamic_pricing_count": csr_only,
        "updated_at_utc": now_iso,
    }


if __name__ == "__main__":
    summary = run_price_watch()
    print(json.dumps(summary, ensure_ascii=False))
