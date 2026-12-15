import csv
import io
import logging
import time
import zipfile
from datetime import datetime, date
from typing import Any, Dict, List, Optional

from curl_cffi import requests

from .config import BHAVCOPY_URL, MAX_RETRIES, REQUEST_TIMEOUT, RETRY_DELAY

logger = logging.getLogger(__name__)


def fetch_bhavcopy(day: date) -> Optional[List[Dict[str, str]]]:
    """
    Download NSE's official end-of-day F&O file for one date.
    Returns None when there is no file (weekend, holiday, or not published yet).
    """
    url = BHAVCOPY_URL.format(ymd=day.strftime("%Y%m%d"))
    error = None
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            resp = requests.get(url, impersonate="chrome124", timeout=REQUEST_TIMEOUT)
            if resp.status_code == 404:
                return None
            if resp.status_code == 200:
                with zipfile.ZipFile(io.BytesIO(resp.content)) as z:
                    return list(csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]), "utf-8")))
            error = f"HTTP {resp.status_code}"
        except Exception as e:
            error = e
        logger.warning("Bhavcopy %s attempt %d failed: %s", day, attempt, error)
        time.sleep(RETRY_DELAY * attempt)
    raise RuntimeError(f"Failed to download NSE bhavcopy for {day}: {error}")


def build_bundle(rows: List[Dict[str, str]], symbol: str, day: date) -> Dict[str, Any]:
    """Turn bhavcopy rows into per-expiry option chains in the shape OIAnalyzer expects."""
    chains: Dict[str, Dict[float, Dict[str, Any]]] = {}
    spot = 0.0
    for r in rows:
        if r["TckrSymb"] != symbol or r["OptnTp"] not in ("CE", "PE"):
            continue
        spot = float(r["UndrlygPric"])
        lot = float(r["NewBrdLotQty"])  # the file counts units; NSE's option chain shows contracts
        expiry = datetime.strptime(r["XpryDt"], "%Y-%m-%d").strftime("%d-%b-%Y")
        strike = float(r["StrkPric"])
        leg = chains.setdefault(expiry, {}).setdefault(strike, {"strikePrice": strike})
        close = float(r["LastPric"]) or float(r["ClsPric"])
        leg[r["OptnTp"]] = {
            "openInterest": float(r["OpnIntrst"]) / lot,
            "changeinOpenInterest": float(r["ChngInOpnIntrst"]) / lot,
            "totalTradedVolume": int(r["TtlTradgVol"]),
            "lastPrice": close,
            "change": round(close - float(r["PrvsClsgPric"]), 2),
        }
    if not chains:
        raise RuntimeError(f"No {symbol} options in the NSE bhavcopy for {day}")

    records = {"underlyingValue": spot, "timestamp": day.strftime("%d-%b-%Y 15:30:00")}
    return {
        "classified_expiries": classify_expiries(list(chains), day),
        "option_chains": {
            exp: {"records": records, "filtered": {"data": list(strikes.values())}}
            for exp, strikes in chains.items()
        },
    }


def classify_expiries(expiry_dates: List[str], ref_date: date) -> Dict[str, Any]:
    """
    Pick the actionable weekly and monthly expiries. On expiry day the expiring contract is
    useless for tomorrow's trade, so the active weekly advances to the next one.
    """
    parsed = sorted(datetime.strptime(e, "%d-%b-%Y").date() for e in expiry_dates)
    active = [d for d in parsed if d > ref_date]
    if not active:
        raise RuntimeError(f"No expiry after {ref_date}")
    weekly = active[0]
    monthly = max(d for d in active if (d.year, d.month) == (weekly.year, weekly.month))
    expired = ref_date.strftime("%d-%b-%Y") if ref_date in parsed else None
    return {
        "active_weekly": weekly.strftime("%d-%b-%Y"),
        "active_monthly": monthly.strftime("%d-%b-%Y"),
        "expired_today": expired,
        "is_expiry_day": expired is not None,
    }
