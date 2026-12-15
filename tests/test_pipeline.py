"""Self-contained verification test for EOD OI Analysis pipeline."""
import sys
from datetime import date
from pathlib import Path

# Add project root to sys.path
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from src.analyzer import OIAnalyzer
from src.fetcher import build_bundle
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

    # Buildup verification
    assert analyzer._classify_buildup(10, 5000, is_call=True) == "Long Buildup"
    assert analyzer._classify_buildup(-10, 5000, is_call=True) == "Short Buildup (Call Writing)"
    assert analyzer._classify_buildup(10, -5000, is_call=True) == "Short Covering (Bullish Squeeze)"

    # Flow ratio keeps its direction when a side closes positions
    flow = analyzer._flow_ratio
    assert flow(150, 100) == 1.5           # both added: plain ratio
    assert flow(714046, -80840) == 9.99    # puts added, calls closed: bullish
    assert flow(-99344, 827369) == 0       # puts closed, calls added: bearish
    assert flow(-100, -200) == 2           # both closed, more calls: bullish
    assert flow(0, 0) == 1

    # 2. Test Directional Shift Detection
    prev_summary = {
        "underlying_price": 22600.0,
        "max_pain": 22600.0,
        "totals": {"atm_pcr_oi": 0.75, "atm_pcr_chg_oi": 0.70},
        "sentiment": {"verdict": "STRONG_BEARISH"},
        "sr_levels": {"resistance_1": 22700, "support_1": 22500}
    }

    curr_summary = {
        "underlying_price": 22750.0,
        "max_pain": 22750.0,
        "totals": {"atm_pcr_oi": 1.25, "atm_pcr_chg_oi": 1.40},
        "sentiment": {"verdict": "STRONG_BULLISH"},
        "sr_levels": {"resistance_1": 22900, "support_1": 22700}
    }

    shift = analyzer.detect_market_shift(curr_summary, prev_summary)
    assert shift["shift_status"] == "BULLISH_REVERSAL", f"Expected BULLISH_REVERSAL, got {shift['shift_status']}"
    assert shift["pcr_delta"] == 0.5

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

    # 3. Test Storage Manager snapshot persistence
    storage = StorageManager()
    assert storage.snapshot_dir.exists(), "Snapshot directory does not exist"

    print("ALL VERIFICATION CHECKS PASSED SUCCESSFULLY.")

if __name__ == "__main__":
    test_pipeline()
