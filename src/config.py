import os
from pathlib import Path

# Paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
SNAPSHOT_DIR = DATA_DIR / "snapshots"
HISTORY_FILE = DATA_DIR / "history.json"
REPORTS_DIR = BASE_DIR / "reports"
DOCS_DIR = BASE_DIR / "docs"

# Ensure directories exist
for path in [SNAPSHOT_DIR, REPORTS_DIR, DOCS_DIR]:
    path.mkdir(parents=True, exist_ok=True)

# NSE's official end-of-day F&O file (one zip per trading day)
BHAVCOPY_URL = "https://nsearchives.nseindia.com/content/fo/BhavCopy_NSE_FO_0_0_0_{ymd}_F_0000.csv.zip"

# Symbols mapping & strike steps
SYMBOLS_CONFIG = {
    "NIFTY": {
        "symbol_type": "Indices",
        "strike_step": 50,
        "lot_size": 25,
        "display_name": "NIFTY 50"
    },
    "BANKNIFTY": {
        "symbol_type": "Indices",
        "strike_step": 100,
        "lot_size": 15,
        "display_name": "NIFTY BANK"
    },
    "FINNIFTY": {
        "symbol_type": "Indices",
        "strike_step": 50,
        "lot_size": 25,
        "display_name": "NIFTY FINANCIAL SERVICES"
    }
}

# Analysis Settings
ATM_STRIKE_WINDOW = 10  # Active battleground: ATM ± 10 strikes (filters out far OTM hedge skew)
REQUEST_TIMEOUT = 18
MAX_RETRIES = 3
RETRY_DELAY = 2.5
