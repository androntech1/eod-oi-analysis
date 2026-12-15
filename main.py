import argparse
import sys
import os
import logging
from datetime import datetime, date, timedelta, timezone

from src.fetcher import build_bundle, fetch_bhavcopy
from src.analyzer import OIAnalyzer
from src.storage import StorageManager
from src.visualizer import generate_chart
from src.reporter import OIReporter
from src.config import REPORTS_DIR, SYMBOLS_CONFIG

IST = timezone(timedelta(hours=5, minutes=30))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger("main")

def print_history_table(symbol: str):
    """Display all saved historical sessions from data/history.json."""
    storage = StorageManager()
    history = storage.get_history(symbol, limit=30)
    if not history:
        print(f"\nNo historical data found for {symbol} yet. Run an analysis first.\n")
        return

    print("\n" + "="*84)
    print(f"  {symbol} HISTORICAL EOD OPEN INTEREST & SHIFT REGISTRY")
    print("="*84)
    print(f"{'Date':<12} | {'Spot Close':<11} | {'ATM PCR':<8} | {'Max Pain':<9} | {'Support':<8} | {'Resist':<8} | {'Regime':<20}")
    print("-" * 84)
    for h in history:
        d = h.get("date", "")
        spot = f"{h.get('underlying_price', 0):,.2f}"
        pcr = f"{h.get('atm_pcr_oi', 1.0):.2f}"
        pain = f"{h.get('max_pain', 0):,.0f}"
        s1 = f"{h.get('support_1', 0):,.0f}"
        r1 = f"{h.get('resistance_1', 0):,.0f}"
        regime = str(h.get('tactical_regime', 'N/A'))[:20]
        print(f"{d:<12} | {spot:<11} | {pcr:<8} | {pain:<9} | {s1:<8} | {r1:<8} | {regime:<20}")
    print("="*84 + "\n")

def print_comparison(symbol: str, date1: str, date2: str):
    """Print detailed side-by-side comparison between two dates."""
    storage = StorageManager()
    comp = storage.compare_sessions(symbol, date1, date2)
    if "error" in comp:
        print(f"\n[ERROR] {comp['error']}\n")
        return

    print("\n" + "="*72)
    print(f"  {symbol} DAY-OVER-DAY SHIFT COMPARISON: {date2} vs {date1}")
    print("="*72)
    print(f"  Spot Price       : {comp['spot_old']:,.2f} -> {comp['spot_new']:,.2f} ({comp['spot_change']:+.2f} pts, {comp['spot_change_pct']:+.2f}%)")
    print(f"  Actionable ATM PCR: {comp['atm_pcr_old']:.2f} -> {comp['atm_pcr_new']:.2f} (Delta: {comp['atm_pcr_delta']:+.2f})")
    print(f"  Max Pain Drift   : {comp['max_pain_old']:,.0f} -> {comp['max_pain_new']:,.0f} ({comp['max_pain_shift']:+.0f} pts)")
    print(f"  Support (S1)     : {comp['support_migration']}")
    print(f"  Resistance (R1)  : {comp['resistance_migration']}")
    print(f"  Regime Evolution : {comp['regime_old']} -> {comp['regime_new']}")
    print("="*72 + "\n")

def analyze_day(symbol: str, day: date, rows: list) -> dict:
    """Analyze one trading session, then save its snapshot, history entry and report."""
    date_str = day.isoformat()
    bundle = build_bundle(rows, symbol, day)
    expiries = bundle["classified_expiries"]
    chains = bundle["option_chains"]

    analyzer = OIAnalyzer(symbol=symbol)
    weekly = analyzer.analyze_chain(chains[expiries["active_weekly"]], expiry=expiries["active_weekly"])
    monthly = analyzer.analyze_chain(chains[expiries["active_monthly"]], expiry=expiries["active_monthly"])

    storage = StorageManager()
    previous = storage.get_previous_snapshot_summary(symbol=symbol, current_date_str=date_str)
    result = {
        "symbol": symbol,
        "date": date_str,
        "is_expiry_day": expiries["is_expiry_day"],
        "expired_today": expiries["expired_today"],
        "weekly_analysis": weekly,
        "monthly_analysis": monthly,
        "market_shift": analyzer.detect_market_shift(weekly, previous),
    }
    storage.save_eod_snapshot(symbol, date_str, result)
    OIReporter().generate_markdown_report(result, date_str=date_str)
    logger.info("Saved %s session %s", symbol, date_str)
    return result

def run(symbol: str = "NIFTY", date_str: str = None, since: str = None, skip_chart: bool = False):
    """Analyze one given date, or every session published since the last saved one."""
    storage = StorageManager()
    today = datetime.now(IST).date()
    if date_str:
        start = end = date.fromisoformat(date_str)
    else:
        end = today
        saved = storage.list_available_dates(symbol)
        if since:
            start = date.fromisoformat(since)
        elif saved:
            start = date.fromisoformat(saved[-1]) + timedelta(days=1)
        else:
            start = today - timedelta(days=30)

    result = None
    day = start
    while day <= end:
        rows = fetch_bhavcopy(day)  # None on weekends, holidays and before publication
        if rows:
            result = analyze_day(symbol, day, rows)
        day += timedelta(days=1)

    if result is None:
        if date_str:
            sys.exit(f"NSE has no F&O file for {date_str} (holiday, or not published yet).")
        # Longest normal market closure is under a week; beyond that the source is broken.
        if (today - start).days > 7:
            sys.exit(f"No NSE data since {start}: check BHAVCOPY_URL.")
        logger.info("No new session published since the last run.")
        return None

    if not skip_chart:
        history = storage.get_history(symbol, limit=44)  # about two months
        # README and its chart always show the newest NIFTY session, even after re-running an old date
        if symbol == "NIFTY" and history[-1]["date"] == result["date"]:
            generate_chart(result, history)
            OIReporter().update_readme(history[-1])
    OIReporter().print_cli_summary(result)

    step_summary = os.getenv("GITHUB_STEP_SUMMARY")
    if step_summary:
        with open(step_summary, "a", encoding="utf-8") as f:
            f.write((REPORTS_DIR / "latest.md").read_text(encoding="utf-8"))
    return result

def main():
    parser = argparse.ArgumentParser(description="NSE EOD Open Interest & Directional Shift Analyzer")
    parser.add_argument("--symbol", type=str, default="NIFTY", choices=list(SYMBOLS_CONFIG.keys()), help="Index symbol")
    parser.add_argument("--date", type=str, default=None, help="Trading date in YYYY-MM-DD (default: every session missing since the last run)")
    parser.add_argument("--history", action="store_true", help="Print table of all past recorded EOD sessions")
    parser.add_argument("--compare", nargs=2, metavar=("DATE_NEW", "DATE_OLD"), help="Compare two historical dates side-by-side (e.g. --compare 2026-09-29 2026-09-28)")
    parser.add_argument("--since", type=str, default=None, help="Re-fetch every session from YYYY-MM-DD to today")
    parser.add_argument("--skip-chart", action="store_true", help="Skip the README chart and summary")
    args = parser.parse_args()

    if args.history:
        print_history_table(symbol=args.symbol)
        return

    if args.compare:
        print_comparison(symbol=args.symbol, date1=args.compare[0], date2=args.compare[1])
        return

    run(symbol=args.symbol, date_str=args.date, since=args.since, skip_chart=args.skip_chart)

if __name__ == "__main__":
    main()
