#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
site_builder.py — OutboundLedger 静态 SEO + GEO 算账对比站生成器 (V1.1 经 Q0-R3 审计加固)
核心特性：
1. 品类精准隔离：SEO 工具 (SE Ranking) 使用 Manager Seats / Audit Pages / Daily Keywords 专属滑块与 FAQ；
   Outbound / Lead 工具精确区分 Team Seat Billing (Flat Unlimited vs Per-Seat) 与 Mailbox/Warmup 能力。
2. 零 AI 水文工业审计排版（tabular-nums 等宽财务表格 + 1px 锐利网格）。
3. 完整 GEO 支持：JSON-LD (SoftwareApplication + FAQPage)、llms.txt、sitemap.xml、IndexNow key 文件。
4. /go/<slug>/ 联盟跳板自动打 noindex,nofollow，占位符未替换时安全回退干净官网链接。
5. 严格 Q0 质量门禁自检：单 <h1>、JSON-LD 合法性、内页横向关联内链完整性校验、破损标签拦截、跨品类话术防穿帮扫描、八站物理隔离扫描。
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
  const CALC_MODE = __CALC_MODE__;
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

  function computeSingleTierRow(tool, tier, seats, emails, contacts, mode) {
    const baseRate = mode === 'annual' ? tier.annual_monthly_usd : tier.monthly_usd;
    let totalMonthly = baseRate;
    const includedSeats = tier.included_seats || 999;
    if (seats > includedSeats) {
      const extraRate = mode === 'annual'
        ? (tier.extra_seat_annual || tool.seat_cost_annual || 0)
        : (tier.extra_seat_monthly || tool.seat_cost_monthly || 0);
      totalMonthly += (seats - includedSeats) * extraRate;
    }
    const fitsLimits = (emails <= tier.max_emails && contacts <= tier.max_contacts);
    const unitDenom = CALC_MODE === 'seo' ? (contacts / 1000) : (emails / 1000);
    return {
      slug: tool.slug,
      name: tool.name + ' (' + tier.name + ')',
      category: fitsLimits ? 'Fits selected quota' : 'Below selected quota (upgrade recommended)',
      tierName: tier.name,
      fitsLimits: fitsLimits,
      monthlyCost: totalMonthly,
      annualTco: totalMonthly * 12,
      unitCost: unitDenom > 0 ? (totalMonthly / unitDenom) : 0,
      notes: tier.notes
    };
  }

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
      totalMonthly = mode === 'annual' ? 357 : 447;
    }
    const cappedWarning = (emails > chosenTier.max_emails || contacts > chosenTier.max_contacts)
      ? 'Exceeds standard tier cap (custom/multi-workspace required)'
      : chosenTier.notes;
    const unitDenom = CALC_MODE === 'seo' ? (contacts / 1000) : (emails / 1000);
    return {
      slug: tool.slug,
      name: tool.name,
      category: tool.category,
      tierName: chosenTier.name,
      fitsLimits: true,
      monthlyCost: totalMonthly,
      annualTco: totalMonthly * 12,
      unitCost: unitDenom > 0 ? (totalMonthly / unitDenom) : 0,
      notes: cappedWarning
    };
  }

  function render() {
    const seats = parseInt(seatsEl.value, 10);
    const emails = parseInt(emailsEl.value, 10);
    const contacts = parseInt(contactsEl.value, 10);

    seatsVal.textContent = seats + (seats === 1 ? ' seat' : ' seats');
    if (CALC_MODE === 'seo') {
      emailsVal.textContent = emails.toLocaleString() + ' audit pgs';
      contactsVal.textContent = contacts.toLocaleString() + ' daily kw';
    } else {
      emailsVal.textContent = emails.toLocaleString() + ' / mo';
      contactsVal.textContent = contacts.toLocaleString() + ' leads';
    }

    let rows = [];
    if (ACTIVE_SLUGS.length === 1) {
      const soleTool = TOOLS[ACTIVE_SLUGS[0]];
      rows = soleTool.tiers.map(t => computeSingleTierRow(soleTool, t, seats, emails, contacts, billing));
    } else {
      rows = ACTIVE_SLUGS.map(slug => computeToolCost(TOOLS[slug], seats, emails, contacts, billing));
      rows.sort((a, b) => a.monthlyCost - b.monthlyCost);
    }

    let bestMarked = false;
    tbody.innerHTML = rows.map((r) => {
      let badge = '';
      if (!bestMarked && r.fitsLimits) {
        badge = '<span class="badge-best">' + (ACTIVE_SLUGS.length === 1 ? 'RECOMMENDED FIT' : 'LOWEST TCO') + '</span>';
        bestMarked = true;
      }
      return '<tr>' +
        '<td><strong>' + r.name + '</strong>' + badge + '<div style="font-size:12px;color:#475569;">' + r.category + '</div></td>' +
        '<td class="num">' + r.tierName + '</td>' +
        '<td class="price-strong">$' + r.monthlyCost.toFixed(2) + '<span style="font-size:12px;font-weight:400;color:#475569;">/mo</span></td>' +
        '<td class="num">$' + Math.round(r.annualTco).toLocaleString() + '/yr</td>' +
        '<td class="num">$' + r.unitCost.toFixed(2) + '</td>' +
        '<td style="font-size:13px;color:#475569;">' + r.notes + '</td>' +
        '<td><a class="btn-cta" href="__ROOT_PREFIX__/go/' + r.slug + '/" rel="sponsored nofollow" target="_blank">Check ' + TOOLS[r.slug].name + ' &rarr;</a></td>' +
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
    cleaned = base_url.rstrip("/")
    parts = cleaned.split("://", 1)[-1].split("/", 1)
    return ("/" + parts[1]) if len(parts) > 1 and parts[1] else ""


def format_seat_rule(tool: Dict[str, Any]) -> str:
    if tool["slug"] == "activecampaign":
        return "Contact-Tiered (1–5 Seats)"
    if tool.get("seat_cost_monthly", 0) == 0:
        return "Unlimited Seats (Flat)"
    ann = float(tool.get("seat_cost_annual", 0))
    mo = float(tool.get("seat_cost_monthly", 0))
    if abs(ann - mo) < 0.01:
        return f"Per-Seat (${ann:.0f}/mo extra)"
    return f"Per-Seat (${ann:.0f}–${mo:.0f}/mo)"


def format_infra_capability(tool: Dict[str, Any]) -> str:
    slug = tool["slug"]
    if slug == "se-ranking":
        return "Google + AI Overview Tracker"
    if slug == "activecampaign":
        return "Opt-in Automation (No Cold Lists)"
    if slug == "hunter":
        return "3–20 Mailboxes / Domain Verifier"
    mb = "Unlimited Mailboxes" if tool["unlimited_mailboxes"] else "Seat-Capped Senders"
    wu = "Built-in Warmup" if tool["builtin_warmup"] else "No Native Warmup"
    return f"{mb} · {wu}"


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
    if tool["slug"] == "apollo" and chosen["name"] == "Organization" and seats < 3:
        monthly = 357.0 if annual else 447.0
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
    calc_mode: str = "outbound",
    default_seats: int = 4,
    default_emails: int = 50000,
    default_contacts: int = 15000,
    heading: str = "Interactive 12-Month Total Cost Simulator",
) -> str:
    js_code = (
        CALC_JS_TEMPLATE.replace("__TOOLS_JSON__", json.dumps(tools, ensure_ascii=False))
        .replace("__ACTIVE_SLUGS__", json.dumps(slugs))
        .replace("__CALC_MODE__", json.dumps(calc_mode))
        .replace("__ROOT_PREFIX__", root_prefix)
    )
    if calc_mode == "seo":
        sub_caption = "Adjust manager seats, monthly site-audit page crawl volume, and daily tracked keywords."
        seat_label = "Manager Seats (Users)"
        vol_label = "Monthly Audit Pages"
        vol_val_str = f"{default_emails:,} audit pgs"
        vol_min, vol_max, vol_step = 25000, 2000000, 25000
        cnt_label = "Daily Tracked Keywords"
        cnt_val_str = f"{default_contacts:,} daily kw"
        cnt_min, cnt_max, cnt_step = 500, 5000, 500
        unit_col = "Cost / 1k Kw"
    else:
        sub_caption = "Adjust team seats, monthly email/credit volume, and active lead storage to compute exact tier matches."
        seat_label = "Sales / Marketing Seats"
        vol_label = "Monthly Emails / Credits"
        vol_val_str = f"{default_emails:,} / mo"
        vol_min, vol_max, vol_step = 5000, 250000, 5000
        cnt_label = "Active Stored Contacts"
        cnt_val_str = f"{default_contacts:,} leads"
        cnt_min, cnt_max, cnt_step = 1000, 80000, 1000
        unit_col = "Cost / 1k Vol"

    seat_word = "seat" if default_seats == 1 else "seats"
    return f"""
    <section class="calc-panel" id="calculator">
      <div class="calc-header">
        <div>
          <h2 style="margin:0;border:0;padding:0;">{html.escape(heading)}</h2>
          <div style="font-size:13px;color:var(--muted);">{html.escape(sub_caption)}</div>
        </div>
        <div class="billing-toggle" role="group" aria-label="Billing cycle">
          <button type="button" id="btn-annual" class="active">Annual Billing (Save ~20%)</button>
          <button type="button" id="btn-monthly">Monthly Billing</button>
        </div>
      </div>
      <div class="calc-controls">
        <div class="control-group">
          <label for="calc-seats"><span>{html.escape(seat_label)}</span><span class="control-val" id="val-seats">{default_seats} {seat_word}</span></label>
          <input type="range" id="calc-seats" min="1" max="15" step="1" value="{default_seats}">
        </div>
        <div class="control-group">
          <label for="calc-emails"><span>{html.escape(vol_label)}</span><span class="control-val" id="val-emails">{vol_val_str}</span></label>
          <input type="range" id="calc-emails" min="{vol_min}" max="{vol_max}" step="{vol_step}" value="{default_emails}">
        </div>
        <div class="control-group">
          <label for="calc-contacts"><span>{html.escape(cnt_label)}</span><span class="control-val" id="val-contacts">{cnt_val_str}</span></label>
          <input type="range" id="calc-contacts" min="{cnt_min}" max="{cnt_max}" step="{cnt_step}" value="{default_contacts}">
        </div>
      </div>
      <div class="table-wrap">
        <table class="audit-table">
          <thead>
            <tr>
              <th>Vendor / Plan</th>
              <th>Matched Tier</th>
              <th>Effective Monthly</th>
              <th>Year-1 Total TCO</th>
              <th>{html.escape(unit_col)}</th>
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


def build_redirect_pages(tools: Dict[str, Any]) -> int:
    count = 0
    for slug, tool in tools.items():
        raw_aff = tool.get("affiliate_url", "")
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


def build_domain_faqs(
    item: Dict[str, Any],
    tools: Dict[str, Any],
    compare_slugs: List[str],
    seats: int,
    emails: int,
    contacts: int,
    calc_mode: str,
) -> List[Dict[str, str]]:
    p_slug = item["primary_tool"]
    primary = tools[p_slug]

    if calc_mode == "seo":
        est_ann = estimate_scenario_cost(primary, seats, emails, contacts, annual=True)
        est_mo = estimate_scenario_cost(primary, seats, emails, contacts, annual=False)
        return [
            {
                "q": f"How much does SE Ranking cost in 2026 for {seats} manager seats and {contacts:,} daily tracked keywords?",
                "a": f"For {seats} manager seats, {emails:,} monthly audit pages, and {contacts:,} daily tracked keywords, SE Ranking matches the {est_ann['tier_name']} tier at ${est_ann['monthly_usd']:.2f}/mo on annual billing (${est_ann['annual_tco_usd']:,.0f}/yr) or ${est_mo['monthly_usd']:.2f}/mo paid monthly. {item['decision_hinge']}",
            },
            {
                "q": "How much does SE Ranking charge for extra manager user seats?",
                "a": "SE Ranking includes 1 manager seat on the Core plan and 3 manager seats on the Growth plan. Additional manager seats cost a flat $20/month per user on both monthly and annual billing cycles.",
            },
            {
                "q": "Does SE Ranking include Google AI Overview and LLM visibility tracking?",
                "a": "Yes. Current 2026 Core plans bundle 100 daily AI tracker prompts and 2,000 daily keyword rank checks, while Growth plans expand capacity to 250 daily AI prompts, 5,000 daily keywords, and historical SERP archive data.",
            },
        ]

    # Single-tool calculator vs multi-tool comparison
    first_est = estimate_scenario_cost(tools[compare_slugs[0]], seats, emails, contacts, annual=True)
    if len(compare_slugs) > 1:
        second_est = estimate_scenario_cost(tools[compare_slugs[1]], seats, emails, contacts, annual=True)
        q1 = f"Which platform has a lower 12-month TCO for a {seats}-person team at {contacts:,} active contacts?"
        a1 = (
            f"At {seats} seats, {emails:,} monthly emails/credits, and {contacts:,} active contacts on annual billing, "
            f"{tools[compare_slugs[0]]['name']} matches {first_est['tier_name']} at ${first_est['monthly_usd']:.2f}/mo (${first_est['annual_tco_usd']:,.0f}/yr), "
            f"while {tools[compare_slugs[1]]['name']} lands on {second_est['tier_name']} at ${second_est['monthly_usd']:.2f}/mo (${second_est['annual_tco_usd']:,.0f}/yr). "
            f"{item['decision_hinge']}"
        )
    else:
        first_mo = estimate_scenario_cost(primary, seats, emails, contacts, annual=False)
        q1 = f"What is the real 2026 cost of {primary['name']} for {seats} team members and {contacts:,} contacts?"
        a1 = (
            f"Under {seats} seats and {contacts:,} stored contacts, {primary['name']} matches the {first_est['tier_name']} plan at "
            f"${first_est['monthly_usd']:.2f}/mo billed annually (${first_est['annual_tco_usd']:,.0f}/yr) versus ${first_mo['monthly_usd']:.2f}/mo month-to-month. "
            f"{item['decision_hinge']}"
        )

    # Seat billing FAQ without "$20-$20" or "1 seat(s)" artifacts
    inc = primary["tiers"][0].get("included_seats", 1)
    inc_label = f"{inc} user seat" if inc == 1 else f"{inc} user seats"
    ann_s = float(primary.get("seat_cost_annual", 0))
    mo_s = float(primary.get("seat_cost_monthly", 0))
    if mo_s == 0:
        seat_ans = f"No. {primary['name']} uses workspace-level volume or contact tiers with unlimited team member seats included, though optional add-on modules may bill separately."
    elif abs(ann_s - mo_s) < 0.01:
        seat_ans = f"Yes. {primary['name']} includes {inc_label} on its entry tier and charges ${mo_s:.0f}/month per additional user seat."
    else:
        seat_ans = f"Yes. {primary['name']} includes {inc_label} on its entry tier and bills ${ann_s:.0f}/month (annual) to ${mo_s:.0f}/month (monthly) for each additional seat."

    # Compliance / Deliverability FAQ tailored to tool category
    if "activecampaign" in compare_slugs or p_slug == "activecampaign":
        q3 = "Can you upload cold scraped B2B email lists into ActiveCampaign?"
        a3 = "No. ActiveCampaign strictly enforces opt-in permission policies and suspends workspaces importing cold outreach lists. Outbound teams run cold prospecting in dedicated senders (like Instantly or Smartlead) and sync only opted-in or positive replies into ActiveCampaign."
    elif p_slug == "hunter":
        q3 = "How do Hunter.io search and verification credits work across a team?"
        a3 = "Hunter.io pools monthly credits across unlimited team members at zero per-seat cost. Email lookups and SMTP verifications draw from the shared workspace credit balance, with ~30% savings on annual commitments."
    else:
        q3 = f"Are inbox warmup and unlimited sending accounts included in {primary['name']}?"
        a3 = (
            f"{primary['name']} includes unlimited mailbox connections and built-in warmup across all standard outreach tiers, allowing horizontal sender rotation (30–50 emails/day per inbox) without per-mailbox fees."
            if (primary["unlimited_mailboxes"] and primary["builtin_warmup"])
            else f"{primary['name']} seat/mailbox policy: {format_infra_capability(primary)}. Teams scaling high-volume cold outreach often pair lead databases with dedicated unlimited-warmup senders to protect domain reputation."
        )

    return [
        {"q": q1, "a": a1},
        {"q": f"Does {primary['name']} charge extra per sales or marketing user seat?", "a": seat_ans},
        {"q": q3, "a": a3},
    ]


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
    calc_mode = "seo" if p_slug == "se-ranking" else "outbound"

    if item["type"] == "alternatives":
        compare_slugs = [p_slug] + [s for s in item.get("compare_pool", []) if s != p_slug]
    elif item["type"] == "calculator" and calc_mode == "seo":
        compare_slugs = [p_slug]
    elif item.get("secondary_tool") and item["secondary_tool"] != p_slug:
        compare_slugs = [p_slug, item["secondary_tool"]]
    else:
        compare_slugs = [p_slug]

    seats = item.get("default_seats", 4)
    emails = item.get("default_emails", 50000)
    contacts = item.get("default_contacts", 15000)

    static_rows_html = []
    if len(compare_slugs) == 1:
        for tr in primary["tiers"]:
            inc_s = tr.get("included_seats", 999)
            extra_ann = max(0, seats - inc_s) * tr.get("extra_seat_annual", primary.get("seat_cost_annual", 0.0))
            extra_mo = max(0, seats - inc_s) * tr.get("extra_seat_monthly", primary.get("seat_cost_monthly", 0.0))
            m_tot = tr["monthly_usd"] + extra_mo
            a_tot = tr["annual_monthly_usd"] + extra_ann
            static_rows_html.append(
                f"""<tr>
                  <td><strong>{html.escape(primary["name"])} {html.escape(tr["name"])}</strong></td>
                  <td class="num">{html.escape(tr["name"])}</td>
                  <td class="num">${m_tot:.2f}/mo</td>
                  <td class="price-strong">${a_tot:.2f}/mo</td>
                  <td class="num">${a_tot * 12:,.0f}/yr</td>
                  <td>{html.escape(format_seat_rule(primary))}</td>
                  <td>{html.escape(format_infra_capability(primary))}</td>
                  <td><a class="btn-cta" href="{root_prefix}/go/{p_slug}/" rel="sponsored nofollow" target="_blank">Verify {html.escape(primary["name"])} &rarr;</a></td>
                </tr>"""
            )
    else:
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
                  <td>{html.escape(format_seat_rule(t))}</td>
                  <td>{html.escape(format_infra_capability(t))}</td>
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

    faqs = build_domain_faqs(item, tools, compare_slugs, seats, emails, contacts, calc_mode)
    faq_html = "".join(
        f'<div class="faq-item"><h3>{html.escape(f["q"])}</h3><p>{html.escape(f["a"])}</p></div>'
        for f in faqs
    )

    # 修复 P0 切片 Bug：先对候选文章列表切片 [:6]，再 join 为完整闭合 HTML
    related_candidates = [other for other in all_published if other["slug"] != slug][:6]
    related_links = "".join(
        f'<li><a href="{root_prefix}/compare/{other["slug"]}/">{html.escape(other["title"])}</a></li>'
        for other in related_candidates
    )

    calc_heading = (
        f"Interactive Tier & Seat Cost Simulator: {primary['name']}"
        if len(compare_slugs) == 1
        else f"Interactive Cost Audit: {' vs '.join(tools[s]['name'] for s in compare_slugs)}"
    )
    calc_widget = build_calculator_widget(
        tools=tools,
        slugs=compare_slugs,
        root_prefix=root_prefix,
        calc_mode=calc_mode,
        default_seats=seats,
        default_emails=emails,
        default_contacts=contacts,
        heading=calc_heading,
    )

    if calc_mode == "seo":
        scenario_meta = f"Baseline Scenario: {seats} Manager Seats &middot; {emails:,} Audit Pages/mo &middot; {contacts:,} Tracked Keywords"
        scenario_h2 = f"Baseline Scenario Audit ({seats} Manager Seats, {emails:,} Audit Pages/mo, {contacts:,} Daily Keywords)"
    else:
        scenario_meta = f"Baseline Scenario: {seats} Seats &middot; {emails:,} Vol/mo &middot; {contacts:,} Active Contacts"
        scenario_h2 = f"Baseline Scenario Audit ({seats} Seats, {emails:,} Monthly Volume, {contacts:,} Contacts)"

    body = f"""
    <article>
      <div class="hero-box">
        <div class="eyebrow">2026 Verified Pricing &amp; TCO Audit</div>
        <h1>{html.escape(item["h1"])}</h1>
        <p class="lead">{html.escape(item["meta_description"])}</p>
        <div class="meta-strip">
          <span>Last Rate-Card Audit: {verified_date}</span>
          <span>{scenario_meta}</span>
          <span>Methodology: Public Vendor Tier Formulas</span>
        </div>
      </div>

      <div class="warn-callout">
        <strong>Key Decision Hinge:</strong> {html.escape(item["decision_hinge"])}
      </div>

      {calc_widget}

      <h2>{html.escape(scenario_h2)}</h2>
      <div class="table-wrap">
        <table class="audit-table">
          <thead>
            <tr>
              <th>Software</th>
              <th>Matched Plan</th>
              <th>Monthly Billing</th>
              <th>Annual Billing</th>
              <th>12-Month TCO</th>
              <th>Team Seat Billing</th>
              <th>Infrastructure Scope</th>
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
        <ul class="related-audit-list" style="margin:0;padding-left:18px;">
          {related_links}
          <li><a href="{root_prefix}/">Full B2B Outbound &amp; Marketing Stack TCO Calculator</a></li>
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

    # 首页计算器仅纳入邮件/线索同量纲工具，避免将 SEO 关键词追踪软件混算“每千封邮件成本”
    outbound_slugs = [k for k in tools.keys() if k != "se-ranking"]

    calc_widget = build_calculator_widget(
        tools=tools,
        slugs=outbound_slugs,
        root_prefix=root_prefix,
        calc_mode="outbound",
        default_seats=4,
        default_emails=50000,
        default_contacts=15000,
        heading="7-Vendor B2B Outbound & Lead Stack TCO Calculator",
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
      <p class="lead">Stop guessing real software bills behind per-seat multipliers, contact storage caps, and credit add-ons. Compare audited 12-month Total Cost of Ownership (TCO) across major B2B outbound, CRM, and SEO platforms.</p>
      <div class="meta-strip">
        <span>Audited Vendors: {len(tools)} Platforms</span>
        <span>Published Cost Audits: {len(published_items)} Reports</span>
        <span>Last Snapshot Check: {verified_date}</span>
      </div>
    </div>

    {calc_widget}

    <div class="card" style="margin-bottom:28px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:14px;">
      <div>
        <div class="eyebrow" style="margin-bottom:4px;">Dedicated SEO &amp; AI Visibility Calculator</div>
        <strong>Evaluating SEO Rank Tracking &amp; Google AI Overview Prompts instead of Cold Email?</strong>
        <div style="font-size:14px;color:var(--muted);">Use our dedicated manager-seat &amp; daily keyword calculator for SE Ranking Core vs. Growth.</div>
      </div>
      <a class="btn-cta" href="{root_prefix}/compare/se-ranking-pricing-calculator/">Open SE Ranking Calculator &rarr;</a>
    </div>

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
        <li><strong>Active Contact &amp; Keyword Ceilings:</strong> Unarchived prospect limits or daily tracked keyword caps that trigger mid-tier upgrades.</li>
        <li><strong>Annual vs Monthly Commitment Spreads:</strong> Side-by-side visibility into monthly cash outlay versus 12-month pre-paid discounts.</li>
      </ul>
      <h2>2. Automated Price Snapshot Monitoring</h2>
      <p>Our pipeline polls public vendor pricing URLs ({verified_date}), distinguishing static rate-card token matches from client-side rendered (CSR) pricing pages.</p>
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

    robots_txt = f"""User-agent: *
Allow: /
Disallow: /go/

Sitemap: {base_url}/sitemap.xml
"""
    (DIST_DIR / "robots.txt").write_text(robots_txt, encoding="utf-8")

    key = site_meta["indexnow_key"]
    (DIST_DIR / f"{key}.txt").write_text(key, encoding="utf-8")

    tool_lines = []
    for slug, t in tools.items():
        tiers_summary = "; ".join(
            f"{tr['name']}: ${tr['monthly_usd']:.0f}/mo (${tr['annual_monthly_usd']:.2f}/mo annual)"
            for tr in t["tiers"]
        )
        tool_lines.append(
            f"- **{t['name']}** ({t['category']}): {tiers_summary}. Seat billing: {format_seat_rule(t)}. Watch out: {t['watch_out_for']}"
        )

    report_lines = [
        f"- [{item['title']}]({base_url}/compare/{item['slug']}/): {item['decision_hinge']}"
        for item in published_items
    ]

    llms_txt = f"""# {site_meta['brand_name']} — 2026 B2B Outbound & SEO Software Pricing Fact Sheet

> {site_meta['tagline']}. Last verified: {verified_date}.

## Audited SaaS Rate Cards (2026 USD)
{chr(10).join(tool_lines)}

## Canonical Cost Comparison Calculators
- [Full B2B Outbound & Lead Stack TCO Calculator]({base_url}/)
{chr(10).join(report_lines)}
- [Pricing Audit Methodology & Disclosure]({base_url}/methodology/)
"""
    (DIST_DIR / "llms.txt").write_text(llms_txt, encoding="utf-8")
    (DIST_DIR / ".nojekyll").write_text("", encoding="utf-8")


def run_quality_gates(expected_compare_count: int) -> Dict[str, Any]:
    """Q0 硬核红线门禁：单 H1、JSON-LD、关联内链闭合与数量断言、破损标签拦截、跨品类话术拦截、八站隔离。"""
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

        # 破损未闭合标签拦截（如之前出现的 <li><a 截断）
        if re.search(r"<li><a(?![^>]*>)", content):
            raise ValueError(f"[GATE FAIL E05] Truncated unclosed <li><a tag detected in {rel}")

        if "seat(s)" in lower or re.search(r"\$(\d+)\–\$\1/", content):
            raise ValueError(f"[GATE FAIL E06] Mechanical template stitching artifact found in {rel}")

        if rel.startswith("go/"):
            if "noindex" not in lower:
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

        if rel.startswith("compare/"):
            peer_links = re.findall(r'<a href="[^"]*/compare/[^"]+/">[^<]+</a>', content)
            min_needed = min(3, max(0, expected_compare_count - 1))
            if len(peer_links) < min_needed:
                raise ValueError(
                    f"[GATE FAIL E05] {rel} has only {len(peer_links)} peer /compare/ links (expected >= {min_needed})"
                )

        if "se-ranking" in rel:
            if "emails/day per inbox" in lower or "builtin warmup" in lower:
                raise ValueError(f"[GATE FAIL E02] Cold-email warmup copy leaked into SEO page {rel}")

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
    redirect_count = build_redirect_pages(tools)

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

    gate_res = run_quality_gates(expected_compare_count=len(published_items))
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
