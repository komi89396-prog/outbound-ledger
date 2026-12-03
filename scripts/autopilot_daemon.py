#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
autopilot_daemon.py — 海外高佣联盟站 24h 自动挂机总控引擎
用法：
  首次启动激活首批 6 个王牌词：python3 scripts/autopilot_daemon.py --init
  每日自动推进 2 个新词：      python3 scripts/autopilot_daemon.py --daily --batch 2
  仅重编与巡检不发新词：      python3 scripts/autopilot_daemon.py --rebuild
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sqlite3
import sys
from pathlib import Path
from typing import Any, Dict, List

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / "scripts"))

import indexnow_pinger  # noqa: E402
import price_watcher  # noqa: E402
import site_builder  # noqa: E402

AFFILIATES_PATH = BASE_DIR / "config" / "affiliates.json"
KEYWORDS_PATH = BASE_DIR / "config" / "keywords_queue.json"
DB_PATH = BASE_DIR / "db" / "autopilot.sqlite"
REPORT_PATH = BASE_DIR / "reports" / "latest_status.json"


def ensure_ledger_db(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS run_ledger (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            run_at_utc TEXT NOT NULL,
            mode TEXT NOT NULL,
            newly_published_count INTEGER NOT NULL,
            total_published_pages INTEGER NOT NULL,
            pending_queue_count INTEGER NOT NULL,
            live_vendor_200_count INTEGER NOT NULL,
            configured_affiliate_ids INTEGER NOT NULL,
            indexnow_status TEXT NOT NULL,
            actual_commission_usd REAL NOT NULL DEFAULT 0.0,
            notes TEXT
        )
        """
    )
    conn.commit()


def count_configured_affiliates(tools: Dict[str, Any]) -> int:
    configured = 0
    for t in tools.values():
        url = t.get("affiliate_url", "")
        if url and "YOUR_ID_HERE" not in url:
            configured += 1
    return configured


def run_pipeline(mode: str, batch_size: int = 2, skip_price_watch: bool = False) -> Dict[str, Any]:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)

    now_iso = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    today = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")

    aff_data = json.loads(AFFILIATES_PATH.read_text(encoding="utf-8"))
    base_url = aff_data["site_meta"]["base_url"].rstrip("/")
    tools = aff_data["tools"]
    queue: List[Dict[str, Any]] = json.loads(KEYWORDS_PATH.read_text(encoding="utf-8"))

    newly_published_urls: List[str] = []
    newly_slugs: List[str] = []

    if mode == "init":
        for item in queue:
            if item.get("status") == "ready_initial":
                item["status"] = "published"
                item["published_date"] = today
                newly_slugs.append(item["slug"])
                newly_published_urls.append(f"{base_url}/compare/{item['slug']}/")
    elif mode == "daily":
        promoted = 0
        for item in queue:
            if item.get("status") in ("pending", "ready_initial") and promoted < batch_size:
                item["status"] = "published"
                item["published_date"] = today
                newly_slugs.append(item["slug"])
                newly_published_urls.append(f"{base_url}/compare/{item['slug']}/")
                promoted += 1

    if newly_slugs:
        KEYWORDS_PATH.write_text(
            json.dumps(queue, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    watch_res = {
        "checked_count": len(tools),
        "live_200_count": 0,
        "static_rate_matched_count": 0,
        "csr_dynamic_pricing_count": 0,
    }
    if not skip_price_watch:
        watch_res = price_watcher.run_price_watch()
    elif (BASE_DIR / "config" / "price_snapshots.json").exists():
        snap = json.loads((BASE_DIR / "config" / "price_snapshots.json").read_text(encoding="utf-8"))
        t_snaps = snap.get("tools", {}).values()
        watch_res["live_200_count"] = sum(1 for v in t_snaps if v.get("http_status") == 200)
        watch_res["static_rate_matched_count"] = sum(1 for v in t_snaps if v.get("check_state") == "live_200_rate_matched")
        watch_res["csr_dynamic_pricing_count"] = sum(1 for v in t_snaps if v.get("check_state") == "live_200_csr_only")

    build_res = site_builder.build_site()

    ping_urls = [f"{base_url}/", f"{base_url}/methodology/"] + [
        f"{base_url}/compare/{x['slug']}/" for x in queue if x.get("status") == "published"
    ]
    ping_res = indexnow_pinger.ping_indexnow(ping_urls)

    pending_count = sum(1 for x in queue if x.get("status") in ("pending", "ready_initial"))
    published_count = sum(1 for x in queue if x.get("status") == "published")
    configured_affs = count_configured_affiliates(tools)

    conn = sqlite3.connect(DB_PATH)
    ensure_ledger_db(conn)
    conn.execute(
        """
        INSERT INTO run_ledger (
            run_at_utc, mode, newly_published_count, total_published_pages,
            pending_queue_count, live_vendor_200_count, configured_affiliate_ids,
            indexnow_status, actual_commission_usd, notes
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0.0, ?)
        """,
        (
            now_iso,
            mode,
            len(newly_slugs),
            build_res["total_canonical_urls"],
            pending_count,
            watch_res["live_200_count"],
            configured_affs,
            ping_res["status"],
            json.dumps({"new_slugs": newly_slugs}, ensure_ascii=False),
        ),
    )
    conn.commit()
    conn.close()

    status_report = {
        "run_at_utc": now_iso,
        "mode": mode,
        "base_url": base_url,
        "newly_published_slugs": newly_slugs,
        "published_comparisons": published_count,
        "total_indexable_pages": build_res["total_canonical_urls"],
        "pending_keywords_in_queue": pending_count,
        "days_of_auto_drip_remaining": (pending_count + 1) // 2,
        "vendor_pricing_live_200": f"{watch_res['live_200_count']}/{watch_res['checked_count']}",
        "vendor_static_rate_verified": f"{watch_res.get('static_rate_matched_count', 0)}/{watch_res['checked_count']}",
        "vendor_csr_dynamic_pages": f"{watch_res.get('csr_dynamic_pricing_count', 0)}/{watch_res['checked_count']}",
        "configured_affiliate_links": f"{configured_affs}/{len(tools)}",
        "indexnow_ping": ping_res,
        "quality_gate": build_res["gate_status"],
        "actual_commission_usd": 0.0,
    }
    REPORT_PATH.write_text(
        json.dumps(status_report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return status_report


def main() -> None:
    parser = argparse.ArgumentParser(description="OutboundLedger Affiliate SEO/GEO Autopilot")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--init", action="store_true", help="Publish initial batch & build site")
    group.add_argument("--daily", action="store_true", help="Daily drip publish from queue")
    group.add_argument("--rebuild", action="store_true", help="Rebuild static site without popping queue")
    parser.add_argument("--batch", type=int, default=2, help="Keywords to publish per daily run")
    parser.add_argument("--skip-watch", action="store_true", help="Skip live HTTP price check")
    args = parser.parse_args()

    mode = "init" if args.init else ("daily" if args.daily else "rebuild")
    res = run_pipeline(mode=mode, batch_size=args.batch, skip_price_watch=args.skip_watch)
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
