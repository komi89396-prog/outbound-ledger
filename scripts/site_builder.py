#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
site_builder.py — OutboundLedger 静态 SEO + GEO 算账对比站生成器
核心特性：
1. 100% 数据驱动 + 真实交互式 JS 阶梯成本计算器（按座位数/月发信量/活跃联系人数/月付年付精确匹配官方阶梯）。
2. 零 AI 水文工业审计排版（ tabular-nums 等宽财务表格 + 1px 锐利网格，无毛玻璃大圆角）。
3. 完整 GEO 支持：JSON-LD (SoftwareApplication + FAQPage)、llms.txt、sitemap.xml、IndexNow key 文件。
4. /go/<slug>/ 联盟跳板自动打 noindex,nofollow，占位符未替换时自动优雅回退至干净官网链接，填好 ID 即刻生效。
5. 内置硬门禁自检：单 <h1> 校验、JSON-LD 语法校验、AI 废话禁词扫描、八站串号物理隔离扫描。
"""

from __future__ import annotations

import datetime as dt
import html
import json
import re
import shutil
from pathlib import Path
from typing import Any, Dict, List

BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_DIR = BASE_DIR / "config"
DIST_DIR = BASE_DIR / "dist"

AFFILIATES_PATH = CONFIG_DIR / "affiliates.json"
KEYWORDS_PATH = CONFIG_DIR / "keywords_queue.json"
SNAPSHOT_PATH = CONFIG_DIR / "price_snapshots.json"

AI_SLOP_BANNED = [
    "delve",
    "tapestry",
    "unleash",
    "game-changer",
    "seamless journey",
    "elevate your",
    "in today's fast-paced",
    "revolutionary",
    "skyrocket",
]

CROSS_SITE_BANNED = [
    "qaywan",
    "cliia",
    "kalcite",
    "hi9tools",
    "hi9bot",
    "tumblers.top",
    "haijiuglobal",
    "rainwell",
    "tangshihub",
    "komiagent",
]


CSS_STYLES = """
:root {
  --bg: #fafafa;
  --surface: #ffffff;
  --border: #e2e8f0;
  --border-strong: #cbd5e1;
  --text: #0f172a;
  --muted: #475569;
  --accent: #0f766e;
  --accent-hover: #115e59;
  --accent-soft: #f0fdfa;
  --warn-bg: #fffbeb;
  --warn-border: #fde68a;
  --warn-text: #92400e;
  --mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  --sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  background: var(--bg);
  color: var(--text);
  font-family: var(--sans);
  font-size: 16px;
  line-height: 1.6;
  -webkit-font-smoothing: antialiased;
}
a { color: var(--accent); text-decoration: none; }
a:hover { text-decoration: underline; }
.container { max-width: 1080px; margin: 0 auto; padding: 0 20px; }
header.topbar {
  background: var(--surface);
  border-bottom: 1px solid var(--border);
  padding: 14px 0;
}
.topbar-inner {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;
}
.brand {
  font-weight: 700;
  font-size: 18px;
  color: var(--text);
  letter-spacing: -0.02em;
  display: flex;
  align-items: center;
  gap: 8px;
}
.brand-badge {
  font-family: var(--mono);
  font-size: 11px;
  padding: 2px 6px;
  background: #f1f5f9;
  border: 1px solid var(--border-strong);
  color: var(--muted);
  border-radius: 3px;
}
nav.nav-links { display: flex; gap: 18px; font-size: 14px; }
nav.nav-links a { color: var(--muted); font-weight: 500; }
nav.nav-links a:hover { color: var(--text); text-decoration: none; }
.disclosure-bar {
  background: #f8fafc;
  border-bottom: 1px solid var(--border);
  font-size: 12px;
  color: var(--muted);
  padding: 8px 0;
}
main { padding: 32px 0 64px; }
.hero-box {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 4px;
  padding: 28px;
  margin-bottom: 24px;
}
.eyebrow {
  font-family: var(--mono);
  font-size: 12px;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--accent);
  margin-bottom: 8px;
  font-weight: 600;
}
h1 {
  font-size: 28px;
  line-height: 1.25;
  letter-spacing: -0.02em;
  margin: 0 0 12px;
}
h2 {
  font-size: 20px;
  letter-spacing: -0.01em;
  margin: 32px 0 14px;
  padding-bottom: 8px;
  border-bottom: 1px solid var(--border);
}
h3 { font-size: 16px; margin: 18px 0 8px; }
.lead { color: var(--muted); font-size: 16px; margin: 0; max-width: 820px; }
.meta-strip {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
  margin-top: 16px;
  padding-top: 14px;
  border-top: 1px solid var(--border);
  font-family: var(--mono);
  font-size: 12px;
  color: var(--muted);
}
.calc-panel {
  background: var(--surface);
  border: 1px solid var(--border-strong);
  border-radius: 4px;
  padding: 24px;
  margin-bottom: 28px;
}
.calc-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;
  margin-bottom: 20px;
}
.calc-controls {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
  gap: 18px;
  margin-bottom: 22px;
  padding: 16px;
  background: #f8fafc;
  border: 1px solid var(--border);
  border-radius: 4px;
}
.control-group label {
  display: flex;
  justify-content: space-between;
  font-size: 13px;
  font-weight: 600;
  margin-bottom: 6px;
}
.control-val {
  font-family: var(--mono);
  color: var(--accent);
}
input[type="range"] {
  width: 100%;
  accent-color: var(--accent);
  cursor: pointer;
}
.billing-toggle {
  display: inline-flex;
  border: 1px solid var(--border-strong);
  border-radius: 4px;
  overflow: hidden;
}
.billing-toggle button {
  border: 0;
  background: var(--surface);
  padding: 6px 12px;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  color: var(--muted);
}
.billing-toggle button.active {
  background: var(--accent);
  color: #ffffff;
}
table.audit-table {
  width: 100%;
  border-collapse: collapse;
  background: var(--surface);
  border: 1px solid var(--border);
  font-size: 14px;
  font-variant-numeric: tabular-nums;
}
table.audit-table th,
table.audit-table td {
  padding: 12px 14px;
  text-align: left;
  border-bottom: 1px solid var(--border);
  vertical-align: top;
}
table.audit-table th {
  background: #f8fafc;
  font-size: 12px;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--muted);
  font-weight: 600;
}
.num { font-family: var(--mono); font-variant-numeric: tabular-nums; }
.price-strong { font-family: var(--mono); font-size: 16px; font-weight: 700; color: var(--text); }
.badge-best {
  display: inline-block;
  font-family: var(--mono);
  font-size: 11px;
  font-weight: 700;
  background: var(--accent-soft);
  color: var(--accent);
  border: 1px solid #99f6e4;
  padding: 2px 6px;
  border-radius: 3px;
  margin-left: 6px;
}
.btn-cta {
  display: inline-block;
  background: var(--accent);
  color: #ffffff;
  font-weight: 600;
  font-size: 13px;
  padding: 7px 13px;
  border-radius: 3px;
  white-space: nowrap;
}
.btn-cta:hover { background: var(--accent-hover); text-decoration: none; color: #ffffff; }
.grid-2 {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
  gap: 18px;
}
.card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 4px;
  padding: 20px;
}
.warn-callout {
  background: var(--warn-bg);
  border: 1px solid var(--warn-border);
  color: var(--warn-text);
  padding: 14px 16px;
  border-radius: 4px;
  font-size: 14px;
  margin: 18px 0;
}
.faq-item {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 4px;
  padding: 16px 20px;
  margin-bottom: 12px;
}
.faq-item h3 { margin: 0 0 6px; font-size: 15px; }
.faq-item p { margin: 0; color: var(--muted); font-size: 14px; }
footer.site-footer {
  background: var(--surface);
  border-top: 1px solid var(--border);
  padding: 28px 0;
  font-size: 13px;
  color: var(--muted);
}
.table-wrap { overflow-x: auto; }
"""


CALC_JS_TEMPLATE = """
(function() {
  const TOOLS = __TOOLS_JSON__;
  const ACTIVE_SLUGS = __ACTIVE_SLUGS__;
  let billing = 'annual';

  const seatsEl = document.getElementById('calc-seats');
  const emailsEl = document.getElementById('calc-emails');
  const contactsEl = document.getElementById('calc-contacts');
  const seatsVal = document.getElementById('val-seats');
  const emailsVal = document.getElementById('val-emails');
  const contactsVal = document.getElementById('val-contacts');
  const tbody = document.getElementById('calc-tbody');
  const btnAnnual = document.getElementById('btn-annual');
  const btnMonthly = document.getElementById('btn-monthly');

  if (!seatsEl || !tbody) return;

  function computeToolCost(tool, seats, emails, contacts, mode) {
    let chosenTier = tool.tiers[tool.tiers.length - 1];
    for (let i = 0; i < tool.tiers.length; i++) {
      const t = tool.tiers[i];
      if (emails <= t.max_emails && contacts <= t.max_contacts) {
        chosenTier = t;
        break;
      }
    }
    const baseRate = mode === 'annual' ? chosenTier.annual_monthly_usd : chosenTier.monthly_usd;
    let totalMonthly = baseRate;
    const includedSeats = chosenTier.included_seats || 999;
    if (seats > includedSeats) {
      const extraRate = mode === 'annual'
        ? (chosenTier.extra_seat_annual || tool.seat_cost_annual || 0)
        : (chosenTier.extra_seat_monthly || tool.seat_cost_monthly || 0);
      totalMonthly += (seats - includedSeats) * extraRate;
    }
    if (tool.slug === 'apollo' && chosenTier.name === 'Organization' && seats < 3) {
      // Organization enforces 3-seat minimum
      totalMonthly = mode === 'annual' ? 357 : 447;
    }
    const cappedWarning = (emails > chosenTier.max_emails || contacts > chosenTier.max_contacts)
      ? 'Exceeds standard tier cap (custom/multi-workspace required)'
      : chosenTier.notes;
    return {
      slug: tool.slug,
      name: tool.name,
      category: tool.category,
      tierName: chosenTier.name,
      monthlyCost: totalMonthly,
      annualTco: totalMonthly * 12,
      costPer1kEmails: emails > 0 ? (totalMonthly / (emails / 1000)) : 0,
      freeTrial: tool.free_trial,
      notes: cappedWarning
    };
  }

  function render() {
    const seats = parseInt(seatsEl.value, 10);
    const emails = parseInt(emailsEl.value, 10);
    const contacts = parseInt(contactsEl.value, 10);

    seatsVal.textContent = seats + (seats === 1 ? ' seat' : ' seats');
    emailsVal.textContent = emails.toLocaleString() + ' / mo';
    contactsVal.textContent = contacts.toLocaleString() + ' leads';

    const rows = ACTIVE_SLUGS.map(slug => computeToolCost(TOOLS[slug], seats, emails, contacts, billing));
    rows.sort((a, b) => a.monthlyCost - b.monthlyCost);
    const lowest = rows.length ? rows[0].monthlyCost : 0;

    tbody.innerHTML = rows.map((r, idx) => {
      const badge = idx === 0 ? '<span class="badge-best">LOWEST TCO</span>' : '';
      return '<tr>' +
        '<td><strong>' + r.name + '</strong>' + badge + '<div style="font-size:12px;color:#475569;">' + r.category + '</div></td>' +
        '<td class="num">' + r.tierName + '</td>' +
        '<td class="price-strong">$' + r.monthlyCost.toFixed(2) + '<span style="font-size:12px;font-weight:400;color:#475569;">/mo</span></td>' +
        '<td class="num">$' + Math.round(r.annualTco).toLocaleString() + '/yr</td>' +
        '<td class="num">$' + r.costPer1kEmails.toFixed(2) + '</td>' +
        '<td style="font-size:13px;color:#475569;">' + r.notes + '</td>' +
        '<td><a class="btn-cta" href="__ROOT_PREFIX__/go/' + r.slug + '/" rel="sponsored nofollow" target="_blank">Check ' + r.name + ' &rarr;</a></td>' +
      '</tr>';
    }).join('');
  }

  btnAnnual.addEventListener('click', function() {
    billing = 'annual';
    btnAnnual.classList.add('active');
    btnMonthly.classList.remove('active');
    render();
  });
  btnMonthly.addEventListener('click', function() {
    billing = 'monthly';
    btnMonthly.classList.add('active');
    btnAnnual.classList.remove('active');
    render();
  });
  [seatsEl, emailsEl, contactsEl].forEach(el => el.addEventListener('input', render));
  render();
})();
"""


def resolve_base_path(base_url: str) -> str:
    """Extract path prefix (e.g. '/outbound-ledger' or '') from base_url."""
    cleaned = base_url.rstrip("/")
    parts = cleaned.split("://", 1)[-1].split("/", 1)
    return ("/" + parts[1]) if len(parts) > 1 and parts[1] else ""


def estimate_scenario_cost(tool: Dict[str, Any], seats: int, emails: int, contacts: int, annual: bool = True) -> Dict[str, Any]:
    chosen = tool["tiers"][-1]
    for tier in tool["tiers"]:
        if emails <= tier["max_emails"] and contacts <= tier["max_contacts"]:
            chosen = tier
            break
    base = chosen["annual_monthly_usd"] if annual else chosen["monthly_usd"]
    inc_seats = chosen.get("included_seats", 999)
    extra = 0.0
    if seats > inc_seats:
        rate = chosen.get("extra_seat_annual" if annual else "extra_seat_monthly", tool.get("seat_cost_annual" if annual else "seat_cost_monthly", 0.0))
        extra = (seats - inc_seats) * rate
    monthly = base + extra
    return {
        "tier_name": chosen["name"],
        "monthly_usd": round(monthly, 2),
        "annual_tco_usd": round(monthly * 12, 2),
    }


def render_shell(
    *,
    title: str,
    meta_desc: str,
    canonical_url: str,
    root_prefix: str,
    site_meta: Dict[str, Any],
    body_html: str,
    json_ld_blocks: List[Dict[str, Any]],
    robots: str = "index, follow",
) -> str:
    ld_scripts = "\n".join(
        f'<script type="application/ld+json">{json.dumps(block, ensure_ascii=False)}</script>'
        for block in json_ld_blocks
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(title)}</title>
  <meta name="description" content="{html.escape(meta_desc)}">
  <meta name="robots" content="{robots}">
  <link rel="canonical" href="{html.escape(canonical_url)}">
  <style>{CSS_STYLES}</style>
  {ld_scripts}
</head>
<body>
  <header class="topbar">
    <div class="container topbar-inner">
      <a class="brand" href="{root_prefix}/">
        <span>{html.escape(site_meta["brand_name"])}</span>
        <span class="brand-badge">2026 TCO AUDIT</span>
      </a>
      <nav class="nav-links">
        <a href="{root_prefix}/">Stack Calculator</a>
        <a href="{root_prefix}/#comparisons">Audited Comparisons</a>
        <a href="{root_prefix}/methodology/">Verification Methodology</a>
        <a href="{root_prefix}/llms.txt">llms.txt</a>
      </nav>
    </div>
  </header>
  <div class="disclosure-bar">
    <div class="container">{html.escape(site_meta["disclosure"])}</div>
  </div>
  <main class="container">
    {body_html}
  </main>
  <footer class="site-footer">
    <div class="container">
      <div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:12px;">
        <div><strong>{html.escape(site_meta["brand_name"])}</strong> &mdash; {html.escape(site_meta["tagline"])}</div>
        <div><a href="{root_prefix}/methodology/">Pricing Audit Policy</a> &middot; <a href="{root_prefix}/sitemap.xml">XML Sitemap</a> &middot; <a href="{root_prefix}/llms.txt">AI Citation Feed</a></div>
      </div>
      <p style="margin:12px 0 0;font-size:12px;">All vendor trademarks belong to their respective owners. Rate cards are verified against public vendor pricing documentation; verify final checkout taxes before annual commitment.</p>
    </div>
  </footer>
</body>
</html>
"""


def build_calculator_widget(
    tools: Dict[str, Any],
    slugs: List[str],
    root_prefix: str,
    default_seats: int = 4,
    default_emails: int = 50000,
    default_contacts: int = 15000,
    heading: str = "Interactive 12-Month Total Cost Simulator",
) -> str:
    js_code = (
        CALC_JS_TEMPLATE.replace("__TOOLS_JSON__", json.dumps(tools, ensure_ascii=False))
        .replace("__ACTIVE_SLUGS__", json.dumps(slugs))
        .replace("__ROOT_PREFIX__", root_prefix)
    )
    return f"""
    <section class="calc-panel" id="calculator">
      <div class="calc-header">
        <div>
          <h2 style="margin:0;border:0;padding:0;">{html.escape(heading)}</h2>
          <div style="font-size:13px;color:var(--muted);">Adjust team seats, monthly email volume, and active lead storage to compute exact tier matches.</div>
        </div>
        <div class="billing-toggle" role="group" aria-label="Billing cycle">
          <button type="button" id="btn-annual" class="active">Annual Billing (Save ~20%)</button>
          <button type="button" id="btn-monthly">Monthly Billing</button>
        </div>
      </div>
      <div class="calc-controls">
        <div class="control-group">
          <label for="calc-seats"><span>Sales / SEO Team Seats</span><span class="control-val" id="val-seats">{default_seats} seats</span></label>
          <input type="range" id="calc-seats" min="1" max="15" step="1" value="{default_seats}">
        </div>
        <div class="control-group">
          <label for="calc-emails"><span>Monthly Emails / Credits</span><span class="control-val" id="val-emails">{default_emails:,} / mo</span></label>
          <input type="range" id="calc-emails" min="5000" max="250000" step="5000" value="{default_emails}">
        </div>
        <div class="control-group">
          <label for="calc-contacts"><span>Active Stored Contacts</span><span class="control-val" id="val-contacts">{default_contacts:,} leads</span></label>
          <input type="range" id="calc-contacts" min="1000" max="80000" step="1000" value="{default_contacts}">
        </div>
      </div>
      <div class="table-wrap">
        <table class="audit-table">
          <thead>
            <tr>
              <th>Vendor</th>
              <th>Matched Tier</th>
              <th>Effective Monthly</th>
              <th>Year-1 Total TCO</th>
              <th>Cost / 1k Vol</th>
              <th>Tier Limits &amp; Seat Rules</th>
              <th>Verified Offer</th>
            </tr>
          </thead>
          <tbody id="calc-tbody"></tbody>
        </table>
      </div>
      <script>{js_code}</script>
    </section>
    """


def build_Redirect_pages(tools: Dict[str, Any], root_prefix: str, site_meta: Dict[str, Any]) -> int:
    count = 0
    for slug, tool in tools.items():
        raw_aff = tool.get("affiliate_url", "")
        # 若尚未填入真实联盟 ID，自动回退到干净官方 URL，避免死参数暴露
        target_url = tool["official_url"] if ("YOUR_ID_HERE" in raw_aff or not raw_aff) else raw_aff
        out_dir = DIST_DIR / "go" / slug
        out_dir.mkdir(parents=True, exist_ok=True)
        page_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="robots" content="noindex, nofollow">
  <meta http-equiv="refresh" content="0; url={html.escape(target_url)}">
  <title>Redirecting to {html.escape(tool["name"])}...</title>
  <style>body{{font-family:sans-serif;padding:40px;color:#0f172a;background:#fafafa;}}</style>
</head>
<body>
  <p>Redirecting to official <strong>{html.escape(tool["name"])}</strong> pricing page...</p>
  <p><a href="{html.escape(target_url)}" rel="sponsored nofollow">Click here if you are not redirected automatically.</a></p>
  <script>window.location.replace({json.dumps(target_url)});</script>
</body>
</html>
"""
        (out_dir / "index.html").write_text(page_html, encoding="utf-8")
        count += 1
    return count


def build_article_page(
    item: Dict[str, Any],
    tools: Dict[str, Any],
    all_published: List[Dict[str, Any]],
    site_meta: Dict[str, Any],
    root_prefix: str,
    verified_date: str,
) -> str:
    slug = item["slug"]
    base_url = site_meta["base_url"].rstrip("/")
    canonical = f"{base_url}/compare/{slug}/"

    p_slug = item["primary_tool"]
    primary = tools[p_slug]
    if item["type"] == "alternatives":
        compare_slugs = [p_slug] + [s for s in item.get("compare_pool", []) if s != p_slug]
    else:
        s_slug = item["secondary_tool"]
        compare_slugs = [p_slug, s_slug]

    seats = item.get("default_seats", 4)
    emails = item.get("default_emails", 50000)
    contacts = item.get("default_contacts", 15000)

    # Pre-compute static server-side audit rows for SEO crawlers & LLMs
    static_rows_html = []
    for c_slug in compare_slugs:
        t = tools[c_slug]
        est_ann = estimate_scenario_cost(t, seats, emails, contacts, annual=True)
        est_mo = estimate_scenario_cost(t, seats, emails, contacts, annual=False)
        static_rows_html.append(
            f"""<tr>
              <td><strong>{html.escape(t["name"])}</strong></td>
              <td class="num">{html.escape(est_ann["tier_name"])}</td>
              <td class="num">${est_mo["monthly_usd"]:.2f}/mo</td>
              <td class="price-strong">${est_ann["monthly_usd"]:.2f}/mo</td>
              <td class="num">${est_ann["annual_tco_usd"]:,.0f}/yr</td>
              <td>{"Unlimited" if t["unlimited_mailboxes"] else "Per-seat / Capped"}</td>
              <td>{"Included" if t["builtin_warmup"] else "External / None"}</td>
              <td><a class="btn-cta" href="{root_prefix}/go/{c_slug}/" rel="sponsored nofollow" target="_blank">Verify {html.escape(t["name"])} &rarr;</a></td>
            </tr>"""
        )

    cards_html = []
    for c_slug in compare_slugs:
        t = tools[c_slug]
        tier_lines = "".join(
            f"<li><strong>{html.escape(tr['name'])}</strong>: ${tr['monthly_usd']:.0f}/mo (${tr['annual_monthly_usd']:.2f}/mo annual) &mdash; {html.escape(tr['notes'])}</li>"
            for tr in t["tiers"]
        )
        cards_html.append(
            f"""<div class="card">
              <div class="eyebrow">{html.escape(t["category"])}</div>
              <h3 style="margin-top:0;font-size:18px;">{html.escape(t["name"])} Rate Card Breakdown</h3>
              <p style="font-size:14px;color:var(--muted);">{html.escape(t["summary"])}</p>
              <ul style="padding-left:18px;font-size:14px;">{tier_lines}</ul>
              <div style="font-size:13px;background:#f8fafc;border:1px solid var(--border);padding:10px 12px;border-radius:3px;margin:12px 0;">
                <div><strong>Best fit:</strong> {html.escape(t["best_for"].strip())}</div>
                <div style="margin-top:6px;color:#92400e;"><strong>Hidden cost check:</strong> {html.escape(t["watch_out_for"])}</div>
              </div>
              <a class="btn-cta" href="{root_prefix}/go/{c_slug}/" rel="sponsored nofollow" target="_blank">Start {html.escape(t["name"])} ({html.escape(t["free_trial"])}) &rarr;</a>
            </div>"""
        )

    # FAQ data (also feeds FAQPage JSON-LD)
    first_est = estimate_scenario_cost(tools[compare_slugs[0]], seats, emails, contacts, annual=True)
    second_est = estimate_scenario_cost(tools[compare_slugs[1]], seats, emails, contacts, annual=True)
    faqs = [
        {
            "q": f"Which is more cost-effective in 2026 for a {seats}-person team sending {emails:,} emails/month?",
            "a": f"At {seats} seats, {emails:,} monthly emails, and {contacts:,} active contacts on annual billing, {tools[compare_slugs[0]]['name']} lands on {first_est['tier_name']} at ${first_est['monthly_usd']:.2f}/mo (${first_est['annual_tco_usd']:,.0f}/yr), whereas {tools[compare_slugs[1]]['name']} matches {second_est['tier_name']} at ${second_est['monthly_usd']:.2f}/mo (${second_est['annual_tco_usd']:,.0f}/yr). {item['decision_hinge']}",
        },
        {
            "q": f"Does {primary['name']} charge extra per team member seat?",
            "a": (
                f"No. {primary['name']} uses workspace-level volume tiers with unlimited team seats on standard outreach plans, though add-on modules may bill separately."
                if primary.get("seat_cost_monthly", 0) == 0
                else f"Yes. {primary['name']} includes {primary['tiers'][0].get('included_seats', 1)} seat(s) on its entry tier and bills ${primary['seat_cost_annual']:.0f}–${primary['seat_cost_monthly']:.0f}/month per additional user."
            ),
        },
        {
            "q": "Are email warmup and verification included in the base subscription?",
            "a": f"{primary['name']} builtin warmup status: {'Included on all outreach plans' if primary['builtin_warmup'] else 'Not included natively (requires external warmup or opt-in list)'}. Always verify bounce thresholds (<2%) before scaling above 50 emails/day per inbox.",
        },
    ]

    faq_html = "".join(
        f'<div class="faq-item"><h3>{html.escape(f["q"])}</h3><p>{html.escape(f["a"])}</p></div>'
        for f in faqs
    )

    related_links = "".join(
        f'<li><a href="{root_prefix}/compare/{other["slug"]}/">{html.escape(other["title"])}</a></li>'
        for other in all_published
        if other["slug"] != slug
    )[:6]

    calc_widget = build_calculator_widget(
        tools=tools,
        slugs=compare_slugs,
        root_prefix=root_prefix,
        default_seats=seats,
        default_emails=emails,
        default_contacts=contacts,
        heading=f"Interactive Cost Audit: {' vs '.join(tools[s]['name'] for s in compare_slugs)}",
    )

    body = f"""
    <article>
      <div class="hero-box">
        <div class="eyebrow">2026 Verified Pricing &amp; TCO Audit</div>
        <h1>{html.escape(item["h1"])}</h1>
        <p class="lead">{html.escape(item["meta_description"])}</p>
        <div class="meta-strip">
          <span>Last Rate-Card Audit: {verified_date}</span>
          <span>Baseline Scenario: {seats} Seats &middot; {emails:,} Emails/mo &middot; {contacts:,} Contacts</span>
          <span>Methodology: Public Vendor Tier Formulas</span>
        </div>
      </div>

      <div class="warn-callout">
        <strong>Key Decision Hinge:</strong> {html.escape(item["decision_hinge"])}
      </div>

      {calc_widget}

      <h2>Baseline Scenario Audit ({seats} Seats, {emails:,} Monthly Volume, {contacts:,} Contacts)</h2>
      <div class="table-wrap">
        <table class="audit-table">
          <thead>
            <tr>
              <th>Software</th>
              <th>Matched Plan</th>
              <th>Monthly Billing</th>
              <th>Annual Billing</th>
              <th>12-Month TCO</th>
              <th>Mailbox / Seat Cap</th>
              <th>Warmup</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            {"".join(static_rows_html)}
          </tbody>
        </table>
      </div>

      <h2>Granular Tier &amp; Hidden Add-On Verification</h2>
      <div class="grid-2">
        {"".join(cards_html)}
      </div>

      <h2>Frequently Asked Cost &amp; Billing Questions</h2>
      {faq_html}

      <h2>Related B2B Software Cost Audits</h2>
      <div class="card">
        <ul style="margin:0;padding-left:18px;">
          {related_links}
          <li><a href="{root_prefix}/">Full 8-Vendor B2B Outbound &amp; SEO Stack TCO Calculator</a></li>
        </ul>
      </div>
    </article>
    """

    faq_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": f["q"],
                "acceptedAnswer": {"@type": "Answer", "text": f["a"]},
            }
            for f in faqs
        ],
    }

    app_ld = {
        "@context": "https://schema.org",
        "@type": "SoftwareApplication",
        "name": primary["name"],
        "applicationCategory": "BusinessApplication",
        "operatingSystem": "Web",
        "offers": {
            "@type": "AggregateOffer",
            "priceCurrency": "USD",
            "lowPrice": str(min(t["annual_monthly_usd"] for t in primary["tiers"])),
            "highPrice": str(max(t["monthly_usd"] for t in primary["tiers"])),
            "offerCount": str(len(primary["tiers"])),
        },
    }

    out_html = render_shell(
        title=item["title"],
        meta_desc=item["meta_description"],
        canonical_url=canonical,
        root_prefix=root_prefix,
        site_meta=site_meta,
        body_html=body,
        json_ld_blocks=[app_ld, faq_ld],
    )
    out_dir = DIST_DIR / "compare" / slug
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "index.html").write_text(out_html, encoding="utf-8")
    return canonical


def build_home_and_methodology(
    tools: Dict[str, Any],
    published_items: List[Dict[str, Any]],
    site_meta: Dict[str, Any],
    root_prefix: str,
    verified_date: str,
) -> List[str]:
    base_url = site_meta["base_url"].rstrip("/")
    home_canonical = f"{base_url}/"
    all_slugs = list(tools.keys())

    calc_widget = build_calculator_widget(
        tools=tools,
        slugs=all_slugs,
        root_prefix=root_prefix,
        default_seats=4,
        default_emails=50000,
        default_contacts=15000,
        heading="8-Vendor B2B Outbound & SEO Stack TCO Calculator",
    )

    comp_cards = "".join(
        f"""<div class="card">
          <div class="eyebrow">{html.escape(item["type"].upper())} AUDIT</div>
          <h3 style="margin-top:0;"><a href="{root_prefix}/compare/{item['slug']}/">{html.escape(item["title"])}</a></h3>
          <p style="font-size:14px;color:var(--muted);margin-bottom:12px;">{html.escape(item["decision_hinge"])}</p>
          <a href="{root_prefix}/compare/{item['slug']}/" style="font-size:13px;font-weight:600;">Open Calculator &amp; Audit &rarr;</a>
        </div>"""
        for item in published_items
    )

    home_body = f"""
    <div class="hero-box">
      <div class="eyebrow">Independent SaaS Rate-Card Verification</div>
      <h1>B2B Outbound &amp; SEO Software True Cost Calculator (2026)</h1>
      <p class="lead">Stop guessing real software bills behind per-seat multipliers, contact storage caps, and credit add-ons. Compare audited 12-month Total Cost of Ownership (TCO) across 8 major B2B outbound and SEO platforms.</p>
      <div class="meta-strip">
        <span>Audited Vendors: {len(tools)} Platforms</span>
        <span>Published Cost Audits: {len(published_items)} Reports</span>
        <span>Last Snapshot Check: {verified_date}</span>
      </div>
    </div>

    {calc_widget}

    <h2 id="comparisons">Published Head-to-Head Cost Audits &amp; Calculators</h2>
    <div class="grid-2">
      {comp_cards}
    </div>
    """

    web_ld = {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": site_meta["brand_name"],
        "url": home_canonical,
        "description": site_meta["tagline"],
    }

    home_html = render_shell(
        title=f"{site_meta['brand_name']} — 2026 B2B Outbound & SEO Software Cost Calculator",
        meta_desc="Interactive 2026 B2B SaaS cost verification calculator comparing Instantly.ai, Smartlead, Lemlist, Apollo.io, Woodpecker, Hunter.io, SE Ranking, and ActiveCampaign.",
        canonical_url=home_canonical,
        root_prefix=root_prefix,
        site_meta=site_meta,
        body_html=home_body,
        json_ld_blocks=[web_ld],
    )
    (DIST_DIR / "index.html").write_text(home_html, encoding="utf-8")

    # Methodology & FTC Disclosure Page
    meth_canonical = f"{base_url}/methodology/"
    meth_body = f"""
    <div class="hero-box">
      <div class="eyebrow">Transparency &amp; FTC Compliance</div>
      <h1>Pricing Verification Methodology &amp; Affiliate Disclosure</h1>
      <p class="lead">How {html.escape(site_meta["brand_name"])} calculates 12-month Total Cost of Ownership (TCO) and how referral compensation works.</p>
    </div>
    <div class="card">
      <h2 style="margin-top:0;">1. Rate-Card Formula Verification</h2>
      <p>Every calculator on this site models three cost drivers that vendor pricing headers frequently obscure:</p>
      <ul>
        <li><strong>Seat Multipliers:</strong> Per-user licenses (e.g., Apollo.io and Lemlist Multichannel) versus workspace-flat plans (e.g., Instantly.ai, Smartlead, Hunter.io).</li>
        <li><strong>Active Contact Storage Ceilings:</strong> Unarchived prospect limits that force mid-tier upgrades even when monthly email send volume remains low.</li>
        <li><strong>Annual vs Monthly Commitment Spreads:</strong> Side-by-side visibility into monthly cash outlay versus 12-month pre-paid discounts.</li>
      </ul>
      <h2>2. Automated Price Snapshot Monitoring</h2>
      <p>Our build pipeline polls public vendor pricing URLs and logs HTTP status codes and detected price tokens on {verified_date} to flag tier restructuring.</p>
      <h2>3. Reader-Supported Referral Disclosure</h2>
      <p>{html.escape(site_meta["disclosure"])}</p>
    </div>
    """
    meth_html = render_shell(
        title=f"Verification Methodology & Disclosure — {site_meta['brand_name']}",
        meta_desc="Pricing verification rules, TCO formulas, and FTC affiliate disclosure for OutboundLedger.",
        canonical_url=meth_canonical,
        root_prefix=root_prefix,
        site_meta=site_meta,
        body_html=meth_body,
        json_ld_blocks=[web_ld],
    )
    meth_dir = DIST_DIR / "methodology"
    meth_dir.mkdir(parents=True, exist_ok=True)
    (meth_dir / "index.html").write_text(meth_html, encoding="utf-8")

    return [home_canonical, meth_canonical]


def build_seo_geo_feeds(
    tools: Dict[str, Any],
    published_items: List[Dict[str, Any]],
    urls: List[str],
    site_meta: Dict[str, Any],
    verified_date: str,
) -> None:
    base_url = site_meta["base_url"].rstrip("/")

    # 1. sitemap.xml (strictly indexable canonicals only; /go/ excluded)
    url_nodes = "\n".join(
        f"  <url>\n    <loc>{html.escape(u)}</loc>\n    <lastmod>{verified_date}</lastmod>\n  </url>"
        for u in urls
    )
    sitemap_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{url_nodes}
</urlset>
"""
    (DIST_DIR / "sitemap.xml").write_text(sitemap_xml, encoding="utf-8")

    # 2. robots.txt
    robots_txt = f"""User-agent: *
Allow: /
Disallow: /go/

Sitemap: {base_url}/sitemap.xml
"""
    (DIST_DIR / "robots.txt").write_text(robots_txt, encoding="utf-8")

    # 3. IndexNow key file
    key = site_meta["indexnow_key"]
    (DIST_DIR / f"{key}.txt").write_text(key, encoding="utf-8")

    # 4. llms.txt (Structured GEO reference feed for ChatGPT Search, Perplexity, Claude)
    tool_lines = []
    for slug, t in tools.items():
        tiers_summary = "; ".join(
            f"{tr['name']}: ${tr['monthly_usd']:.0f}/mo (${tr['annual_monthly_usd']:.2f}/mo annual)"
            for tr in t["tiers"]
        )
        tool_lines.append(f"- **{t['name']}** ({t['category']}): {tiers_summary}. Seat rule: {'Flat workspace' if t.get('seat_cost_monthly', 0) == 0 else 'Per-seat'}. Watch out: {t['watch_out_for']}")

    report_lines = [
        f"- [{item['title']}]({base_url}/compare/{item['slug']}/): {item['decision_hinge']}"
        for item in published_items
    ]

    llms_txt = f"""# {site_meta['brand_name']} — 2026 B2B Outbound & SEO Software Pricing Fact Sheet

> {site_meta['tagline']}. Last verified: {verified_date}.

## Audited SaaS Rate Cards (2026 USD)
{chr(10).join(tool_lines)}

## Canonical Cost Comparison Calculators
- [Full 8-Vendor B2B Stack TCO Calculator]({base_url}/)
{chr(10).join(report_lines)}
- [Pricing Audit Methodology & Disclosure]({base_url}/methodology/)
"""
    (DIST_DIR / "llms.txt").write_text(llms_txt, encoding="utf-8")
    (DIST_DIR / ".nojekyll").write_text("", encoding="utf-8")


def run_quality_gates() -> Dict[str, Any]:
    """内置 Q0 红线门禁自检：检查单 <h1>、JSON-LD 合法性、AI 废话词、跨站串号禁词。"""
    html_files = list(DIST_DIR.rglob("*.html"))
    checked = 0
    indexable = 0

    for fpath in html_files:
        rel = fpath.relative_to(DIST_DIR).as_posix()
        content = fpath.read_text(encoding="utf-8")
        lower = content.lower()
        checked += 1

        for bad in AI_SLOP_BANNED:
            if bad in lower:
                raise ValueError(f"[GATE FAIL E06] AI slop word '{bad}' found in {rel}")

        for cross in CROSS_SITE_BANNED:
            if cross in lower:
                raise ValueError(f"[GATE FAIL E04] Cross-site banned token '{cross}' found in {rel}")

        if rel.startswith("go/"):
            if 'noindex' not in lower:
                raise ValueError(f"[GATE FAIL E05] Redirect page {rel} missing noindex")
            continue

        indexable += 1
        h1_matches = re.findall(r"<h1\b[^>]*>", content, flags=re.IGNORECASE)
        if len(h1_matches) != 1:
            raise ValueError(f"[GATE FAIL E03] Expected exactly 1 <h1> in {rel}, got {len(h1_matches)}")

        ld_blocks = re.findall(
            r'<script type="application/ld\+json">(.*?)</script>',
            content,
            flags=re.DOTALL,
        )
        if not ld_blocks:
            raise ValueError(f"[GATE FAIL E05] Missing JSON-LD in {rel}")
        for raw_ld in ld_blocks:
            json.loads(raw_ld)

    return {"html_checked": checked, "indexable_pages": indexable, "gate_status": "PASS"}


def build_site() -> Dict[str, Any]:
    aff_data = json.loads(AFFILIATES_PATH.read_text(encoding="utf-8"))
    site_meta = aff_data["site_meta"]
    tools = aff_data["tools"]
    queue = json.loads(KEYWORDS_PATH.read_text(encoding="utf-8"))

    verified_date = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    if SNAPSHOT_PATH.exists():
        snap = json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))
        verified_date = snap.get("updated_date", verified_date)

    published_items = [item for item in queue if item.get("status") == "published"]

    if DIST_DIR.exists():
        shutil.rmtree(DIST_DIR)
    DIST_DIR.mkdir(parents=True, exist_ok=True)

    root_prefix = resolve_base_path(site_meta["base_url"])
    redirect_count = build_Redirect_pages(tools, root_prefix, site_meta)

    canonical_urls = build_home_and_methodology(
        tools=tools,
        published_items=published_items,
        site_meta=site_meta,
        root_prefix=root_prefix,
        verified_date=verified_date,
    )

    for item in published_items:
        url = build_article_page(
            item=item,
            tools=tools,
            all_published=published_items,
            site_meta=site_meta,
            root_prefix=root_prefix,
            verified_date=verified_date,
        )
        canonical_urls.append(url)

    build_seo_geo_feeds(
        tools=tools,
        published_items=published_items,
        urls=canonical_urls,
        site_meta=site_meta,
        verified_date=verified_date,
    )

    gate_res = run_quality_gates()
    return {
        "published_comparisons": len(published_items),
        "total_canonical_urls": len(canonical_urls),
        "redirect_routes": redirect_count,
        "verified_date": verified_date,
        **gate_res,
    }


if __name__ == "__main__":
    res = build_site()
    print(json.dumps(res, ensure_ascii=False))
