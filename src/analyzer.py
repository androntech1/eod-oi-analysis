from typing import Dict, List, Optional, Any
from .config import ATM_STRIKE_WINDOW, SYMBOLS_CONFIG

class OIAnalyzer:
    """Measures open interest at the close. Describes positions; makes no forecast."""

    def __init__(self, symbol: str = "NIFTY"):
        self.symbol = symbol
        self.config = SYMBOLS_CONFIG.get(symbol, {"strike_step": 50})
        self.strike_step = self.config.get("strike_step", 50)

    def analyze_chain(self, raw_chain_data: Dict[str, Any], expiry: str) -> Dict[str, Any]:
        """Analyze a single option chain for a given expiry."""
        records = raw_chain_data.get("records", {})
        filtered = raw_chain_data.get("filtered", {})

        underlying_price = float(records.get("underlyingValue", 0.0))
        timestamp = records.get("timestamp", "")
        chain_rows = filtered.get("data", [])

        if not chain_rows or underlying_price == 0.0:
            return {"error": "Incomplete option chain data"}

        # Calculate ATM Strike
        atm_strike = round(underlying_price / self.strike_step) * self.strike_step

        # Parse strikes
        parsed_strikes = []
        tot_ce_oi = 0.0
        tot_pe_oi = 0.0
        tot_ce_chg_oi = 0.0
        tot_pe_chg_oi = 0.0
        tot_ce_vol = 0
        tot_pe_vol = 0

        atm_ce_ltp = 0.0
        atm_pe_ltp = 0.0

        for row in chain_rows:
            strike = float(row.get("strikePrice", 0))
            ce = row.get("CE", {})
            pe = row.get("PE", {})

            ce_oi = float(ce.get("openInterest", 0) or 0)
            pe_oi = float(pe.get("openInterest", 0) or 0)
            ce_chg_oi = float(ce.get("changeinOpenInterest", 0) or 0)
            pe_chg_oi = float(pe.get("changeinOpenInterest", 0) or 0)
            ce_vol = int(ce.get("totalTradedVolume", 0) or 0)
            pe_vol = int(pe.get("totalTradedVolume", 0) or 0)
            ce_ltp = float(ce.get("lastPrice", 0) or 0)
            pe_ltp = float(pe.get("lastPrice", 0) or 0)
            ce_chg = float(ce.get("change", 0) or 0)
            pe_chg = float(pe.get("change", 0) or 0)

            tot_ce_oi += ce_oi
            tot_pe_oi += pe_oi
            tot_ce_chg_oi += ce_chg_oi
            tot_pe_chg_oi += pe_chg_oi
            tot_ce_vol += ce_vol
            tot_pe_vol += pe_vol

            if strike == atm_strike:
                atm_ce_ltp = ce_ltp
                atm_pe_ltp = pe_ltp

            # Price and OI change tags
            ce_buildup = self._classify_buildup(ce_chg, ce_chg_oi)
            pe_buildup = self._classify_buildup(pe_chg, pe_chg_oi)

            parsed_strikes.append({
                "strikePrice": strike,
                "ce_oi": ce_oi,
                "ce_chg_oi": ce_chg_oi,
                "ce_vol": ce_vol,
                "ce_ltp": ce_ltp,
                "ce_chg": ce_chg,
                "ce_buildup": ce_buildup,
                "pe_oi": pe_oi,
                "pe_chg_oi": pe_chg_oi,
                "pe_vol": pe_vol,
                "pe_ltp": pe_ltp,
                "pe_chg": pe_chg,
                "pe_buildup": pe_buildup
            })

        parsed_strikes.sort(key=lambda x: x["strikePrice"])

        # Strikes near spot (ATM ± 10), so far OTM positions do not dominate the ratios
        atm_window_strikes = [
            s for s in parsed_strikes
            if abs(s["strikePrice"] - atm_strike) <= (ATM_STRIKE_WINDOW * self.strike_step)
        ]

        # Totals near spot
        atm_ce_oi = sum(s["ce_oi"] for s in atm_window_strikes)
        atm_pe_oi = sum(s["pe_oi"] for s in atm_window_strikes)

        atm_pcr_oi = round(atm_pe_oi / atm_ce_oi, 2) if atm_ce_oi > 0 else 1.0

        # Overall (Full Chain) PCR
        total_pcr_oi = round(tot_pe_oi / tot_ce_oi, 2) if tot_ce_oi > 0 else 1.0
        total_pcr_vol = round(tot_pe_vol / tot_ce_vol, 2) if tot_ce_vol > 0 else 1.0

        # ATM straddle, and the ATM strike plus/minus its price
        atm_straddle_premium = round(atm_ce_ltp + atm_pe_ltp, 1)
        range_lower = round(atm_strike - atm_straddle_premium)
        range_upper = round(atm_strike + atm_straddle_premium)

        # Calculate Max Pain
        max_pain_strike = self._calculate_max_pain(parsed_strikes)

        # Strikes with the most OI near spot
        sr_levels = self._extract_sr_levels(atm_window_strikes, underlying_price)

        return {
            "symbol": self.symbol,
            "expiry": expiry,
            "timestamp": timestamp,
            "underlying_price": underlying_price,
            "atm_strike": atm_strike,
            "max_pain": max_pain_strike,
            "atm_straddle": {
                "premium": atm_straddle_premium,
                "range_lower": range_lower,
                "range_upper": range_upper
            },
            "totals": {
                "ce_oi": tot_ce_oi,
                "pe_oi": tot_pe_oi,
                "pcr_oi": total_pcr_oi,
                "pcr_vol": total_pcr_vol,
                "atm_ce_oi": atm_ce_oi,
                "atm_pe_oi": atm_pe_oi,
                "atm_pcr_oi": atm_pcr_oi
            },
            "sr_levels": sr_levels,
            "atm_window_strikes": atm_window_strikes,
            "all_strikes_count": len(parsed_strikes)
        }

    @staticmethod
    def _classify_buildup(price_change: float, oi_change: float) -> str:
        """State what the option's price and OI did. Who bought or wrote is not in the data."""
        price = "up" if price_change > 0 else "down" if price_change < 0 else "flat"
        oi = "up" if oi_change > 0 else "down" if oi_change < 0 else "flat"
        return f"Price {price}, OI {oi}"

    @staticmethod
    def _calculate_max_pain(strikes_data: List[Dict[str, Any]]) -> float:
        """Calculate strike price where option sellers face minimal payout loss."""
        min_loss = float("inf")
        best_strike = 0.0

        all_strikes = [s["strikePrice"] for s in strikes_data]
        for candidate in all_strikes:
            total_loss = 0.0
            for row in strikes_data:
                k = row["strikePrice"]
                ce_oi = row["ce_oi"]
                pe_oi = row["pe_oi"]
                if candidate > k:
                    total_loss += (candidate - k) * ce_oi
                elif candidate < k:
                    total_loss += (k - candidate) * pe_oi

            if total_loss < min_loss:
                min_loss = total_loss
                best_strike = candidate

        return best_strike

    @staticmethod
    def _extract_sr_levels(strikes_data: List[Dict[str, Any]], spot: float) -> Dict[str, Any]:
        """Strikes near spot with the most put OI (support_*) and call OI (resistance_*), and the largest changes."""
        sorted_ce_oi = sorted(strikes_data, key=lambda x: x["ce_oi"], reverse=True)
        sorted_pe_oi = sorted(strikes_data, key=lambda x: x["pe_oi"], reverse=True)

        sorted_ce_chg = sorted(strikes_data, key=lambda x: x["ce_chg_oi"], reverse=True)
        sorted_pe_chg = sorted(strikes_data, key=lambda x: x["pe_chg_oi"], reverse=True)

        sorted_ce_unwind = sorted(strikes_data, key=lambda x: x["ce_chg_oi"])
        sorted_pe_unwind = sorted(strikes_data, key=lambda x: x["pe_chg_oi"])

        return {
            "resistance_1": sorted_ce_oi[0]["strikePrice"] if sorted_ce_oi else spot,
            "resistance_1_oi": sorted_ce_oi[0]["ce_oi"] if sorted_ce_oi else 0,
            "resistance_2": sorted_ce_oi[1]["strikePrice"] if len(sorted_ce_oi) > 1 else spot,
            "resistance_2_oi": sorted_ce_oi[1]["ce_oi"] if len(sorted_ce_oi) > 1 else 0,
            "support_1": sorted_pe_oi[0]["strikePrice"] if sorted_pe_oi else spot,
            "support_1_oi": sorted_pe_oi[0]["pe_oi"] if sorted_pe_oi else 0,
            "support_2": sorted_pe_oi[1]["strikePrice"] if len(sorted_pe_oi) > 1 else spot,
            "support_2_oi": sorted_pe_oi[1]["pe_oi"] if len(sorted_pe_oi) > 1 else 0,
            "max_call_addition_strike": sorted_ce_chg[0]["strikePrice"] if sorted_ce_chg else spot,
            "max_call_addition_oi": sorted_ce_chg[0]["ce_chg_oi"] if sorted_ce_chg else 0,
            "max_put_addition_strike": sorted_pe_chg[0]["strikePrice"] if sorted_pe_chg else spot,
            "max_put_addition_oi": sorted_pe_chg[0]["pe_chg_oi"] if sorted_pe_chg else 0,
            "max_call_unwinding_strike": sorted_ce_unwind[0]["strikePrice"] if sorted_ce_unwind and sorted_ce_unwind[0]["ce_chg_oi"] < 0 else None,
            "max_put_unwinding_strike": sorted_pe_unwind[0]["strikePrice"] if sorted_pe_unwind and sorted_pe_unwind[0]["pe_chg_oi"] < 0 else None,
        }

    def day_over_day(self, current: Dict[str, Any], previous: Optional[Dict[str, Any]]) -> List[str]:
        """What changed since the previous session, as plain measurements."""
        if not previous:
            return []
        spot0, spot1 = previous["underlying_price"], current["underlying_price"]
        pcr0, pcr1 = previous["totals"]["atm_pcr_oi"], current["totals"]["atm_pcr_oi"]
        pain0, pain1 = previous["max_pain"], current["max_pain"]
        sr0, sr1 = previous["sr_levels"], current["sr_levels"]
        details = [
            f"Spot close: {spot0:,.2f} -> {spot1:,.2f} ({spot1 - spot0:+,.2f} pts, {(spot1 / spot0 - 1) * 100:+.2f}%)",
            f"PCR near spot: {pcr0:.2f} -> {pcr1:.2f} ({pcr1 - pcr0:+.2f})",
            f"Max pain: {pain0:,.0f} -> {pain1:,.0f} ({pain1 - pain0:+,.0f} pts)",
            f"Most put OI: {sr0['support_1']:,.0f} -> {sr1['support_1']:,.0f}",
            f"Most call OI: {sr0['resistance_1']:,.0f} -> {sr1['resistance_1']:,.0f}",
        ]
        if previous["expiry"] != current["expiry"]:
            details.append(f"The nearest expiry rolled from {previous['expiry']} to {current['expiry']}, so the option figures are not like for like.")
        return details
