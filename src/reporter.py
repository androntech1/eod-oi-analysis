import os
from pathlib import Path
from datetime import datetime
from typing import Dict, Any

from .config import README_FILE, REPORTS_DIR

class OIReporter:
    """Generates deep institutional Markdown reports and CLI summaries."""

    def __init__(self):
        self.reports_dir = REPORTS_DIR

    def generate_markdown_report(self, analysis_result: Dict[str, Any], date_str: str) -> Path:
        """Generate comprehensive GitHub-flavored Markdown report with actionable intelligence."""
        weekly = analysis_result.get("weekly_analysis", {})
        monthly = analysis_result.get("monthly_analysis", {})
        shift = analysis_result.get("market_shift", {})
        playbook = weekly.get("playbook", {})

        symbol = weekly.get("symbol", "NIFTY")
        spot = weekly.get("underlying_price", 0.0)
        max_pain = weekly.get("max_pain", 0.0)
        totals = weekly.get("totals", {})
        atm_pcr = totals.get("atm_pcr_oi", 1.0)
        atm_pcr_chg = totals.get("atm_pcr_chg_oi", 1.0)
        tot_pcr = totals.get("pcr_oi", 1.0)
        regime = playbook.get("regime", "NEUTRAL").replace("_", " ")
        sr = weekly.get("sr_levels", {})

        md = []
        md.append(f"# 🧠 {symbol} EOD Smart Money & Directional Shift Intelligence")
        md.append(f"**Date:** `{date_str}` | **Market Close:** `{weekly.get('timestamp')}` | **Weekly Expiry:** `{weekly.get('expiry')}` | **Monthly Expiry:** `{monthly.get('expiry')}`\n")

        # Actionable Shift Banner
        shift_headline = shift.get("headline", "Market Analysis Active")
        md.append(f"> ### {shift_headline}\n")

        # Visual Intelligence Card
        md.append("## 📈 Executive Intelligence Card")
        md.append("![EOD Smart Money OI Intelligence Card](latest_oi_chart.png)\n")

        # Institutional Playbook
        md.append("## 🎯 Institutional Playbook & Action Plan for Next Session")
        md.append(f"**Market Regime:** `{regime}` — *{playbook.get('regime_desc', '')}*\n")
        md.append("| Tactical Component | Strategy & Trade Trigger |")
        md.append("| :--- | :--- |")
        md.append(f"| 🟢 **Bullish Trigger** | **{playbook.get('bullish_trigger')}** |")
        md.append(f"| 🔴 **Bearish Trigger** | **{playbook.get('bearish_trigger')}** |")
        md.append(f"| ⚖️ **Straddle Corridor** | **{playbook.get('range_play')}** |")
        md.append(f"| 🎯 **Expected Expiry Band** | **`{playbook.get('expected_range')}`** (ATM Straddle: `{weekly.get('atm_straddle', {}).get('premium', 0):.1f}` pts) |")
        md.append(f"| 🛡️ **Major Support Floor (S1)** | **`{sr.get('support_1'):,.0f}`** (Highest Put OI concentration) |")
        md.append(f"| 🧱 **Major Resistance Wall (R1)** | **`{sr.get('resistance_1'):,.0f}`** (Highest Call OI concentration) |\n")

        # Trapped Writers & Positioning Analysis
        md.append("### ⚡ Trapped Writers & Smart Money Footprint")
        for line in playbook.get("trapped_writers", []):
            md.append(f"- **Risk Alert:** {line}")
        md.append(f"- **Actionable ATM Battleground PCR (ATM ±10):** `{atm_pcr:.2f}` *(Unpolluted by far OTM hedge skew)*")
        md.append(f"- **Intraday Additions PCR (ATM ±10):** `{atm_pcr_chg:.2f}` *(Where fresh margin was deployed today)*")
        md.append(f"- **Full Chain PCR:** `{tot_pcr:.2f}` *(Included for reference; contains far OTM wing hedges)*\n")

        # Day-over-Day Shift Metrics
        if shift.get("has_previous_data"):
            md.append("### 🔄 Day-over-Day Migration")
            for d in shift.get("details", []):
                md.append(f"- {d}")
            md.append("")

        # Weekly vs Monthly Perspective
        m_pcr = monthly.get("totals", {}).get("atm_pcr_oi", monthly.get("totals", {}).get("pcr_oi", 1.0))
        m_regime = monthly.get("playbook", {}).get("regime", monthly.get("sentiment", {}).get("verdict", "NEUTRAL")).replace("_", " ")
        md.append("### 🗓️ Tactical Weekly vs Structural Monthly Alignment")
        md.append(f"- **Weekly Tactical View ({weekly.get('expiry')}):** `{regime}` (ATM PCR: `{atm_pcr:.2f}`)")
        md.append(f"- **Monthly Structural View ({monthly.get('expiry')}):** `{m_regime}` (ATM PCR: `{m_pcr:.2f}`)")
        if regime == m_regime:
            md.append(f"- **Alignment:** Weekly and Monthly trends are **congruent ({regime})**, reinforcing trend durability.")
        else:
            md.append(f"- **Alignment:** **Tactical divergence detected** between weekly momentum (`{regime}`) and monthly backdrop (`{m_regime}`). Anticipate chop at S1/R1 boundaries.")
        md.append("")

        md.append("\n---\n*Auto-generated from the NSE end-of-day bhavcopy. Interactive charts: https://androntech1.github.io/eod-oi-analysis/*")

        content = "\n".join(md)

        # Save dated report and latest.md
        dated_path = self.reports_dir / f"EOD_OI_ANALYSIS_{date_str}.md"
        latest_path = self.reports_dir / "latest.md"

        with open(dated_path, "w", encoding="utf-8") as f:
            f.write(content)
        with open(latest_path, "w", encoding="utf-8") as f:
            f.write(content)

        return dated_path

    def update_readme(self, entry: Dict[str, Any]) -> None:
        """Rewrite the latest-session block in README.md, between its two marker comments."""
        start, end = "<!-- latest:start -->", "<!-- latest:end -->"
        readme = README_FILE.read_text(encoding="utf-8")
        head, rest = readme.split(start, 1)
        tail = rest.split(end, 1)[1]
        day = datetime.strptime(entry["date"], "%Y-%m-%d")
        net = entry["atm_pe_chg"] - entry["atm_ce_chg"]
        block = f"""
## Latest session: {day:%A}, {day.day} {day:%B %Y}

| Spot | Regime | PCR near spot | Net fresh OI | Support | Resistance | Max pain |
| ---: | :--- | ---: | ---: | ---: | ---: | ---: |
| {entry["underlying_price"]:,.2f} | {entry["tactical_regime"].replace("_", " ").capitalize()} | {entry["atm_pcr_oi"]:.2f} | {net:+,.0f} | {entry["support_1"]:,.0f} | {entry["resistance_1"]:,.0f} | {entry["max_pain"]:,.0f} |

[![NIFTY open interest at the latest close](reports/latest_oi_chart.png)](https://androntech1.github.io/eod-oi-analysis/)

[Open the interactive dashboard](https://androntech1.github.io/eod-oi-analysis/) or read the [full report](reports/latest.md).
"""
        README_FILE.write_text(head + start + block + end + tail, encoding="utf-8", newline="\n")

    def print_cli_summary(self, analysis_result: Dict[str, Any]) -> None:
        """Concise, high-impact terminal summary."""
        weekly = analysis_result.get("weekly_analysis", {})
        monthly = analysis_result.get("monthly_analysis", {})
        shift = analysis_result.get("market_shift", {})
        playbook = weekly.get("playbook", {})

        spot = weekly.get("underlying_price", 0.0)
        max_pain = weekly.get("max_pain", 0.0)
        totals = weekly.get("totals", {})
        atm_pcr = totals.get("atm_pcr_oi", 1.0)
        atm_pcr_chg = totals.get("atm_pcr_chg_oi", 1.0)
        regime = playbook.get("regime", "NEUTRAL")
        sr = weekly.get("sr_levels", {})

        print("\n" + "="*72)
        print(f"  {weekly.get('symbol')} EOD SMART MONEY & SHIFT INTELLIGENCE")
        print("="*72)
        print(f"  Market Close       : {weekly.get('timestamp')}")
        print(f"  Spot Price         : {spot:,.2f}")
        print(f"  Max Pain Strike    : {max_pain:,.0f}")
        print(f"  Actionable ATM PCR : {atm_pcr:.2f} (Chg PCR: {atm_pcr_chg:.2f})")
        print(f"  Expected Expiry Band: {playbook.get('expected_range')}")
        print(f"  Major Support (S1) : {sr.get('support_1'):,.0f} (Highest Put OI Wall)")
        print(f"  Major Resistance(R1): {sr.get('resistance_1'):,.0f} (Highest Call OI Wall)")
        print(f"  Tactical Regime    : {regime}")
        print(f"  [+] Bull Trigger   : {playbook.get('bullish_trigger')}")
        print(f"  [-] Bear Trigger   : {playbook.get('bearish_trigger')}")
        print("="*72 + "\n")
