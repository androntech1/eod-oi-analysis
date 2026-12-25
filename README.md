# 📈 NSE EOD Open Interest Report

[![EOD analysis](https://github.com/androntech1/eod-oi-analysis/actions/workflows/eod_oi_analysis.yml/badge.svg)](https://github.com/androntech1/eod-oi-analysis/actions/workflows/eod_oi_analysis.yml)

**[Live dashboard](https://androntech1.github.io/eod-oi-analysis/)** | [BTST scanner](https://androntech1.github.io/btst/)

A daily open interest (OI) report for NSE index options. It reads NSE's official end-of-day F&O file (bhavcopy), records put-call ratios, max pain, the strikes with the most OI and the ATM straddle price, with the change from the previous session. It describes positions at the close and does not forecast.

GitHub Actions runs it every weekday evening (20:17 IST) with a catch-up the next morning (07:53 IST). Each run fills in every session missing since the last one, so late or skipped runs never lose or mislabel a day.

---

<!-- latest:start -->
## Latest session: Thursday, 24 December 2026

| Spot | PCR near spot | Net OI change (puts − calls) | Most put OI | Most call OI | Max pain | ATM straddle |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 25,280.40 | 0.78 | -653,646 | 25,000 | 25,500 | 25,400 | 215.4 |

[![NIFTY open interest at the latest close](reports/latest_oi_chart.png)](https://androntech1.github.io/eod-oi-analysis/)

[Open the interactive dashboard](https://androntech1.github.io/eod-oi-analysis/) or read the [full report](reports/latest.md).
<!-- latest:end -->

---

## 🚀 Key Features

- **Official NSE source**: `BhavCopy_NSE_FO` from `nsearchives.nseindia.com`, one file per trading day. OI is converted from units to contracts.
- **Weekly & Monthly Timeframes**:
  - Automatically isolates nearest upcoming weekly expiry vs current/next monthly expiries.
- **Measures**:
  - **Put-Call Ratio (PCR)**: OI PCR near spot and for the full chain, and volume PCR.
  - **Max Pain**: Exact strike minimizing aggregate loss for option writers.
  - **Most call and put OI**: The strikes near spot holding the most OI, and the largest daily changes.
  - **ATM straddle**: Its price, and the ATM strike plus or minus that price.
  - **Price and OI change**: Whether each option's price and OI rose or fell.
- **Multi-Format Reporting**:
  - 🎨 **PNG Chart**: The chart at the top of this README, redrawn after every session.
  - 📝 **Markdown**: Comprehensive EOD summary in `reports/` and GitHub Job Summary.
  - 🌐 **Interactive dashboard**: `docs/index.html`, a static page that reads `data/`. Trends, per-strike OI, session comparison.

---

## 🌐 Deployment

**Settings → Pages → Source** must be **GitHub Actions**. The workflow publishes `docs/` together with `data/` on every run, and on every push to `main` that touches the code or dashboard.

---

## 🛠️ Local Installation & Usage

### 1. Prerequisites & Virtual Environment

```bash
git clone https://github.com/androntech1/eod-oi-analysis.git
cd eod-oi-analysis

# Create virtual environment
python -m venv .venv

# Activate virtual environment
# Windows:
.\.venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Run Analysis

```bash
# Default: every session published since the last saved one
python main.py --symbol NIFTY

# Analyze BANKNIFTY
python main.py --symbol BANKNIFTY

# One specific date, or re-fetch everything from a date
python main.py --date 2026-09-29
python main.py --since 2026-09-28
```

### 3. Run Self-Verification Tests

```bash
python tests/test_pipeline.py
```

### 4. Preview the dashboard

```bash
mkdir _site && cp -r docs/. _site/ && cp -r data _site/data
python -m http.server -d _site
```

---

## 📂 Project Structure

```text
eod-oi-analysis/
├── .agents/
│   ├── rules/
│   │   ├── antigravity-rtk-rules.md # RTK token optimization rules
│   │   └── ponytail.md              # Ponytail minimal senior dev rules
│   └── skills/                      # Registered agent skills
├── .github/
│   └── workflows/
│       └── eod_oi_analysis.yml      # Automated EOD cron runner & Pages deployer
├── data/
│   ├── history.json                 # Fast-lookup historical time series
│   └── snapshots/                   # Raw & analyzed EOD JSON snapshots
├── docs/
│   └── index.html                   # Interactive GitHub Pages Web Dashboard
├── reports/
│   ├── latest.md                    # Latest EOD Markdown summary
│   ├── latest_oi_chart.png          # Visual chart image embedded in README
│   └── EOD_OI_ANALYSIS_*.md         # Historical Markdown archive
├── src/
│   ├── config.py                    # URLs, symbols, headers & thresholds
│   ├── fetcher.py                   # NSE bhavcopy download & chain builder
│   ├── analyzer.py                  # PCR, max pain, highest-OI strikes, straddle
│   ├── storage.py                   # Historical persistence & lookup
│   ├── visualizer.py                # Publication-grade dark-mode chart plotter
│   └── reporter.py                  # Markdown & CLI formatters
├── tests/
│   └── test_pipeline.py             # Pipeline self-check verification
├── main.py                          # CLI runner entrypoint
├── requirements.txt                 # Dependencies
└── README.md                        # Documentation & Latest Visual Preview
```

---

## ⚖️ What the figures do not tell you

Earlier versions added regime labels, support and resistance walls, and breakout triggers. They were checked against actual NIFTY prices for 60 sessions (28 Sep to 24 Dec 2026) and removed:

- Directional labels were right on 12 of 26 next sessions.
- Max pain missed the expiry close by 299 points on average; assuming no change missed by 272.
- The strike with the most put OI held on 3 of the 12 sessions that touched it, and the most call OI on 6 of 13.
- The straddle range contained the expiry close from 37 of 57 sessions. It is a rough range, not a direction.

This is one three-month period, so it shows no proven edge rather than proof that none exists.

---

## 📜 License & Disclaimer

MIT License. Educational and analytical research tool. Not financial advice. Always perform your own risk management.
