from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

import matplotlib
matplotlib.use("Agg")  # no display in CI
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

from .config import REPORTS_DIR

# Same colors as docs/index.html (dark)
SURFACE, INK, MUTED, GRID = "#191919", "#efefef", "#9c9c9c", "#303030"
CALL, PUT, PAIN = "#e76624", "#338ced", "#00a888"


def generate_chart(result: Dict[str, Any], history: List[Dict[str, Any]]) -> Path:
    """README chart: spot vs OI walls, net fresh OI, and OI by strike for the latest session."""
    weekly = result["weekly_analysis"]
    day = datetime.strptime(result["date"], "%Y-%m-%d")
    labels = [datetime.strptime(h["date"], "%Y-%m-%d").strftime("%d %b").lstrip("0") for h in history]
    x = range(len(history))

    with plt.rc_context({"font.size": 11, "text.color": INK, "axes.labelcolor": MUTED, "xtick.color": MUTED,
                         "ytick.color": MUTED, "axes.facecolor": SURFACE, "figure.facecolor": SURFACE}):
        fig, (walls, net, strikes) = plt.subplots(3, 1, figsize=(11, 11), height_ratios=[5, 2.6, 4], layout="constrained")
        fig.suptitle(f"{result['symbol']} open interest, {day:%a} {day.day} {day:%b %Y} close", fontsize=17, weight="bold", x=0.01, ha="left")

        walls.step(x, [h["resistance_1"] for h in history], where="mid", color=CALL, lw=2, label="Resistance (most call OI)")
        walls.plot(x, [h["underlying_price"] for h in history], color=INK, lw=2.5, label="Spot")
        walls.plot(x, [h["max_pain"] for h in history], color=PAIN, lw=2, ls="--", label="Max pain")
        walls.step(x, [h["support_1"] for h in history], where="mid", color=PUT, lw=2, label="Support (most put OI)")
        walls.set_title("Spot against the OI walls", loc="left", pad=30)

        fresh = [h["atm_pe_chg"] - h["atm_ce_chg"] for h in history]
        net.bar(x, fresh, width=0.6, color=[PUT if v >= 0 else CALL for v in fresh])
        net.axhline(0, color=MUTED, lw=0.8)
        net.set_title("Net fresh OI: puts added minus calls added (contracts)", loc="left")

        for ax in (walls, net):
            step = max(1, len(history) // 10)
            ax.set_xticks(list(x)[::-step], labels[::-step])
            ax.margins(x=0.01)

        rows = weekly["atm_window_strikes"]
        k = range(len(rows))
        strikes.bar([i - 0.2 for i in k], [r["ce_oi"] for r in rows], width=0.37, color=CALL, label="Calls")
        strikes.bar([i + 0.2 for i in k], [r["pe_oi"] for r in rows], width=0.37, color=PUT, label="Puts")
        strikes.set_xticks(list(k)[::2], [f"{r['strikePrice']:,.0f}" for r in rows][::2])
        strikes.margins(x=0.01)
        strikes.set_title(f"OI by strike, {weekly['expiry']} expiry (contracts)", loc="left", pad=30)

        for ax in (walls, net, strikes):
            ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.0f}"))
            ax.grid(axis="y", color=GRID, lw=0.8)
            ax.set_axisbelow(True)
            ax.spines[:].set_visible(False)
            ax.tick_params(length=0)
        for ax in (walls, strikes):
            ax.legend(loc="lower left", bbox_to_anchor=(0, 1), ncols=4, frameon=False, borderaxespad=0.2, handlelength=1.4)

        path = REPORTS_DIR / "latest_oi_chart.png"
        fig.savefig(path, dpi=130)
        plt.close(fig)
    return path
