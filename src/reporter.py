import os
from pathlib import Path
from datetime import datetime
from typing import Dict, Any

from .config import README_FILE, REPORTS_DIR

class OIReporter:
    """Writes the Markdown report, README summary and CLI summary."""

    def __init__(self):
        self.reports_dir = REPORTS_DIR

    def generate_markdown_report(self, analysis_result: Dict[str, Any], date_str: str) -> Path:
        """Write one session's measurements as Markdown."""
        weekly = analysis_result["weekly_analysis"]
        monthly = analysis_result["monthly_analysis"]
        straddle, sr = weekly["atm_straddle"], weekly["sr_levels"]
        ce_chg = sum(s["ce_chg_oi"] for s in weekly["atm_window_strikes"])
        pe_chg = sum(s["pe_chg_oi"] for s in weekly["atm_window_strikes"])

        md = [
            f"# {weekly['symbol']} open interest at the close, {date_str}",
            f"Nearest expiry: {weekly['expiry']} | Monthly expiry: {monthly['expiry']}\n",
            "| Measure | Value |",
            "| :--- | ---: |",
            f"| Spot close | {weekly['underlying_price']:,.2f} |",
            f"| PCR near spot (ATM ± 10 strikes) | {weekly['totals']['atm_pcr_oi']:.2f} |",
            f"| PCR, full chain | {weekly['totals']['pcr_oi']:.2f} |",
            f"| PCR near spot, monthly expiry | {monthly['totals']['atm_pcr_oi']:.2f} |",
            f"| Call OI change near spot (contracts) | {ce_chg:+,.0f} |",
            f"| Put OI change near spot (contracts) | {pe_chg:+,.0f} |",
            f"| Strike with most call OI | {sr['resistance_1']:,.0f} |",
            f"| Strike with most put OI | {sr['support_1']:,.0f} |",
            f"| Max pain | {weekly['max_pain']:,.0f} |",
            f"| ATM straddle price | {straddle['premium']:,.1f} |",
            f"| ATM strike ± straddle | {straddle['range_lower']:,.0f} to {straddle['range_upper']:,.0f} |\n",
        ]
        if analysis_result["day_over_day"]:
            md.append("## Change from the previous session")
            md += [f"- {d}" for d in analysis_result["day_over_day"]]
            md.append("")
        md.append("---\n*These figures describe positions at the close. They are not a forecast or a trade signal. Source: NSE end-of-day bhavcopy. Interactive charts: https://androntech1.github.io/eod-oi-analysis/*\n")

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

| Spot | PCR near spot | Net OI change (puts − calls) | Most put OI | Most call OI | Max pain | ATM straddle |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| {entry["underlying_price"]:,.2f} | {entry["atm_pcr_oi"]:.2f} | {net:+,.0f} | {entry["support_1"]:,.0f} | {entry["resistance_1"]:,.0f} | {entry["max_pain"]:,.0f} | {entry["atm_straddle"]:,.1f} |

[![NIFTY open interest at the latest close](reports/latest_oi_chart.png)](https://androntech1.github.io/eod-oi-analysis/)

[Open the interactive dashboard](https://androntech1.github.io/eod-oi-analysis/) or read the [full report](reports/latest.md).
"""
        README_FILE.write_text(head + start + block + end + tail, encoding="utf-8", newline="\n")

    def print_cli_summary(self, analysis_result: Dict[str, Any]) -> None:
        """Terminal summary."""
        weekly = analysis_result["weekly_analysis"]
        straddle, sr = weekly["atm_straddle"], weekly["sr_levels"]
        print("\n" + "="*72)
        print(f"  {weekly['symbol']} EOD OPEN INTEREST")
        print("="*72)
        print(f"  Market close  : {weekly['timestamp']}")
        print(f"  Spot          : {weekly['underlying_price']:,.2f}")
        print(f"  PCR near spot : {weekly['totals']['atm_pcr_oi']:.2f}")
        print(f"  Most call OI  : {sr['resistance_1']:,.0f}")
        print(f"  Most put OI   : {sr['support_1']:,.0f}")
        print(f"  Max pain      : {weekly['max_pain']:,.0f}")
        print(f"  ATM straddle  : {straddle['premium']:,.1f} ({straddle['range_lower']:,.0f} to {straddle['range_upper']:,.0f})")
        print("="*72 + "\n")
