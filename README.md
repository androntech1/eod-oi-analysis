# 📈 NSE EOD Open Interest & Directional Shift Analyzer

[![EOD analysis](https://github.com/androntech1/eod-oi-analysis/actions/workflows/eod_oi_analysis.yml/badge.svg)](https://github.com/androntech1/eod-oi-analysis/actions/workflows/eod_oi_analysis.yml)

**[Live dashboard](https://androntech1.github.io/eod-oi-analysis/)** | [BTST scanner](https://androntech1.github.io/btst/)

An automated Open Interest (OI) analysis engine for NSE index options. It reads NSE's official end-of-day F&O file (bhavcopy), computes Put-Call Ratios, Max Pain, Support/Resistance walls and derivative buildups, and tracks day-over-day regime shifts.

GitHub Actions runs it every weekday evening (20:17 IST) with a catch-up the next morning (07:53 IST). Each run fills in every session missing since the last one, so late or skipped runs never lose or mislabel a day.

---

<!-- latest:start -->
## Latest session: Monday, 21 December 2026

| Spot | Regime | PCR near spot | Net fresh OI | Support | Resistance | Max pain |
| ---: | :--- | ---: | ---: | ---: | ---: | ---: |
| 25,562.55 | Strong bearish expansion | 0.69 | -1,151,429 | 25,500 | 26,000 | 25,600 |

[![NIFTY open interest at the latest close](reports/latest_oi_chart.png)](https://androntech1.github.io/eod-oi-analysis/)

[Open the interactive dashboard](https://androntech1.github.io/eod-oi-analysis/) or read the [full report](reports/latest.md).
<!-- latest:end -->

---

## 🚀 Key Features

- **Official NSE source**: `BhavCopy_NSE_FO` from `nsearchives.nseindia.com`, one file per trading day. OI is converted from units to contracts.
- **Weekly & Monthly Timeframes**:
  - Automatically isolates nearest upcoming weekly expiry vs current/next monthly expiries.
  - Distinguishes tactical intraday/weekly momentum from structural monthly trends.
- **Quantitative Analytics**:
  - **Put-Call Ratio (PCR)**: Total OI PCR, Volume PCR, and Change-in-OI PCR.
  - **Max Pain**: Exact strike minimizing aggregate loss for option writers.
  - **Support & Resistance**: Dynamic detection of primary walls (S1/R1) and intraday additions/unwinding.
  - **Buildup Classification**: Strike-by-strike breakdown (Long Buildup, Short Covering, Short Buildup, Long Unwinding).
- **Directional Shift Detector**:
  - Compares today's snapshot with previous session to detect trend continuation or reversal (`BULLISH_REVERSAL`, `BEARISH_REVERSAL`, `BULL_CONTINUATION`, `BEAR_CONTINUATION`, `BREAKOUT`, `CONSOLIDATION`).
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
│   ├── analyzer.py                  # PCR, Max Pain, Buildup & Shift detector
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

## ⚖️ Derivative Methodology & Cheat Sheet

| Metric               | Bullish Condition                                  | Bearish Condition                                 | Neutral / Warning              |
| :------------------- | :------------------------------------------------- | :------------------------------------------------ | :----------------------------- |
| **PCR (OI)**         | $> 1.20$                                           | $< 0.80$                                          | $0.80 - 1.20$                  |
| **PCR (Chg OI)**     | $> 1.30$ (Aggressive Put writing)                  | $< 0.75$ (Aggressive Call writing)                | $0.75 - 1.30$                  |
| **Spot vs Max Pain** | Spot $> \text{Max Pain} + 75$                      | Spot $< \text{Max Pain} - 75$                     | Spot $\approx \text{Max Pain}$ |
| **Call Buildup**     | Short Covering (Price $\uparrow$, OI $\downarrow$) | Short Buildup (Price $\downarrow$, OI $\uparrow$) | Long Unwinding                 |
| **Put Buildup**      | Put Writing (Price $\downarrow$, OI $\uparrow$)    | Put Buying (Price $\uparrow$, OI $\uparrow$)      | Put Long Unwinding             |
| **Shift Verdict**    | Support migrating higher, PCR $\uparrow$           | Resistance migrating lower, PCR $\downarrow$      | Sideways Rangebound            |

---

## 📜 License & Disclaimer

MIT License. Educational and analytical research tool. Not financial advice. Always perform your own risk management.
