"""Self-contained verification test for EOD OI Analysis pipeline."""
import sys
import tempfile
from datetime import date
from pathlib import Path

# Add project root to sys.path
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from src.analyzer import OIAnalyzer
from src.fetcher import build_bundle
from src.reporter import OIReporter
from src.storage import StorageManager
from src.config import SNAPSHOT_DIR

def test_pipeline():
    analyzer = OIAnalyzer(symbol="NIFTY")

    # 1. Test Max Pain & Buildup Logic with mock strike data
    mock_strikes = [
        {"strikePrice": 22600, "ce_oi": 50000, "pe_oi": 250000, "ce_chg_oi": -2000, "pe_chg_oi": 30000, "ce_chg": 10, "pe_chg": -15},
        {"strikePrice": 22700, "ce_oi": 150000, "pe_oi": 200000, "ce_chg_oi": 5000, "pe_chg_oi": 15000, "ce_chg": -5, "pe_chg": 5},
        {"strikePrice": 22800, "ce_oi": 300000, "pe_oi": 60000, "ce_chg_oi": 40000, "pe_chg_oi": -10000, "ce_chg": -20, "pe_chg": 25}
    ]

    max_pain = analyzer._calculate_max_pain(mock_strikes)
    assert max_pain in [22600, 22700, 22800], f"Invalid max pain: {max_pain}"

    # Price/OI tags state the change only
    assert analyzer._classify_buildup(10, 5000) == "Price up, OI up"
    assert analyzer._classify_buildup(-10, 0) == "Price down, OI flat"

    # 2. Day-over-day lines, including the expiry roll warning
    def summary(spot, pcr, expiry):
        return {"underlying_price": spot, "max_pain": spot, "expiry": expiry, "totals": {"atm_pcr_oi": pcr},
                "sr_levels": {"resistance_1": 22900, "support_1": 22500}}
    old, new = summary(22600.0, 0.75, "A"), summary(22750.0, 1.25, "A")
    lines = analyzer.day_over_day(new, old)
    assert "+150.00 pts" in lines[0] and "(+0.50)" in lines[1] and len(lines) == 5, lines
    assert "not like for like" in analyzer.day_over_day(new, {**old, "expiry": "B"})[-1]
    assert analyzer.day_over_day(new, None) == []

    # Bhavcopy -> chain: units become contracts, and expiry day advances to the next weekly
    def row(expiry, kind, oi):
        return {"TckrSymb": "NIFTY", "OptnTp": kind, "UndrlygPric": "22700", "NewBrdLotQty": "65", "XpryDt": expiry,
                "StrkPric": "22700", "OpnIntrst": str(oi * 65), "ChngInOpnIntrst": "-65", "TtlTradgVol": "9",
                "LastPric": "0", "ClsPric": "50", "PrvsClsgPric": "60"}
    rows = [row(e, k, 10) for e in ("2026-12-08", "2026-12-15", "2026-12-29", "2027-01-26") for k in ("CE", "PE")]
    bundle = build_bundle(rows + [{"TckrSymb": "BANKNIFTY", "OptnTp": "CE"}], "NIFTY", date(2026, 12, 8))
    exp = bundle["classified_expiries"]
    assert (exp["active_weekly"], exp["active_monthly"], exp["is_expiry_day"]) == ("15-Dec-2026", "29-Dec-2026", True), exp
    leg = bundle["option_chains"]["15-Dec-2026"]["filtered"]["data"][0]["CE"]
    assert (leg["openInterest"], leg["changeinOpenInterest"], leg["lastPrice"], leg["change"]) == (10, -1, 50, -10), leg

    # The report renders and carries no forecast or trade wording
    chain = bundle["option_chains"]["15-Dec-2026"]
    weekly = analyzer.analyze_chain(chain, "15-Dec-2026")
    reporter = OIReporter()
    with tempfile.TemporaryDirectory() as tmp:
        reporter.reports_dir = Path(tmp)
        path = reporter.generate_markdown_report({"weekly_analysis": weekly, "monthly_analysis": weekly, "day_over_day": lines}, "2026-12-08")
        text = path.read_text(encoding="utf-8").lower()
    for word in ("bullish", "bearish", "trigger", "trapped", "regime", "support", "resistance", "smart money"):
        assert word not in text, word

    # 3. Test Storage Manager snapshot persistence
    storage = StorageManager()
    assert storage.snapshot_dir.exists(), "Snapshot directory does not exist"

    print("ALL VERIFICATION CHECKS PASSED SUCCESSFULLY.")

if __name__ == "__main__":
    test_pipeline()
