"""
rule_engine.py
Rule-Based Adjustment Engine — applies corrections the ML model cannot learn well.
Covers all Sri Lankan public holidays, all Poya days, item-specific behaviour,
pre/post holiday effects, weather extremes, and tourist season.
"""

import pandas as pd
import numpy as np
from datetime import datetime


# ═══════════════════════════════════════════════════════════════
# ALL SRI LANKAN PUBLIC HOLIDAYS — override multipliers
# Source: Department of Public Holidays, Sri Lanka + Buddhist calendar
# ═══════════════════════════════════════════════════════════════

# Overall demand multiplier per holiday (applied unless an item-specific rule overrides)
HOLIDAY_MULTIPLIER = {
    # ── Buddhist Poya Days (full-moon / no alcohol / vegetarian day) ──
    "Duruthu Poya":              1.10,
    "Navam Poya":                1.10,
    "Medin Poya":                1.10,
    "Bak Poya":                  1.10,
    "Vesak Full Moon":           1.85,   # biggest Buddhist holiday
    "Vesak Holiday":             1.75,
    "Poson Poya":                1.40,
    "Esala Poya":                1.15,
    "Nikini Poya":               1.10,
    "Binara Poya":               1.10,
    "Vap Poya":                  1.25,
    "Il Poya":                   1.10,
    "Unduvap Poya":              1.10,

    # ── Sinhala & Tamil New Year (April) ──
    "Sinhala & Tamil New Year":  2.20,
    "Sinhala New Year Day 2":    2.00,

    # ── Tamil / Hindu ──
    "Thai Pongal":               1.50,
    "Deepavali":                 1.60,
    "Thai Pusam Cavadee":        1.20,
    "Milad-Un-Nabi":             1.30,

    # ── Muslim ──
    "Eid ul Fitr":               1.80,   # end of Ramadan — very high demand
    "Eid ul Adha":               1.70,
    "Day Before Eid ul Fitr":    1.60,

    # ── National / Civic ──
    "Independence Day":          1.30,
    "May Day":                   1.25,
    "National Day":              1.20,
    "Milad Un Nabi":             1.30,

    # ── Christian ──
    "Christmas":                 1.70,
    "Christmas Eve":             1.50,
    "Good Friday":               1.05,   # solemn fasting day — not a festive boost; fish items spike via item rules

    # ── New Year ──
    "New Year Eve":              1.90,
    "New Year Day":              1.60,
    "Day Before New Year":       1.50,
}

# ═══════════════════════════════════════════════════════════════
# ITEM × HOLIDAY — fine-grained overrides
# These override the general holiday multiplier for specific items.
# Key insight: Vesak = vegetarian = meat dishes drop sharply.
# ═══════════════════════════════════════════════════════════════

ITEM_HOLIDAY_RULES = {
    # ─── Vesak / Buddhist Poya days — meat dishes WAY down, veg up ───
    ("Devilled Chicken",  "Vesak Full Moon"):        0.40,
    ("Devilled Chicken",  "Vesak Holiday"):           0.45,
    ("Devilled Chicken",  "Poson Poya"):              0.65,
    ("Devilled Chicken",  "Duruthu Poya"):            0.80,
    ("Devilled Chicken",  "Navam Poya"):              0.80,
    ("Devilled Chicken",  "Medin Poya"):              0.80,
    ("Devilled Chicken",  "Bak Poya"):                0.80,
    ("Devilled Chicken",  "Esala Poya"):              0.80,
    ("Devilled Chicken",  "Nikini Poya"):             0.80,
    ("Devilled Chicken",  "Binara Poya"):             0.80,
    ("Devilled Chicken",  "Vap Poya"):                0.80,
    ("Devilled Chicken",  "Il Poya"):                 0.80,
    ("Devilled Chicken",  "Unduvap Poya"):            0.80,
    ("Devilled Chicken",  "Good Friday"):             0.75,   # Christians avoid meat
    ("Devilled Chicken",  "Sinhala & Tamil New Year"):1.00,   # traditional Avurudu food, not chicken
    ("Devilled Chicken",  "Sinhala New Year Day 2"):  1.00,
    ("Devilled Chicken",  "Thai Pongal"):             0.90,   # vegetarian-leaning Tamil harvest festival
    ("Devilled Chicken",  "Eid ul Fitr"):             0.70,   # non-halal = no Muslim customers
    ("Devilled Chicken",  "Eid ul Adha"):             0.70,
    ("Devilled Chicken",  "Deepavali"):              0.85,   # Hindu festival — traditionally vegetarian

    ("Fish Curry",        "Vesak Full Moon"):         0.50,
    ("Fish Curry",        "Vesak Holiday"):           0.55,
    ("Fish Curry",        "Poson Poya"):              0.70,
    ("Fish Curry",        "Duruthu Poya"):            0.85,
    ("Fish Curry",        "Navam Poya"):              0.85,
    ("Fish Curry",        "Medin Poya"):              0.85,
    ("Fish Curry",        "Bak Poya"):                0.85,
    ("Fish Curry",        "Esala Poya"):              0.85,
    ("Fish Curry",        "Nikini Poya"):             0.85,
    ("Fish Curry",        "Binara Poya"):             0.85,
    ("Fish Curry",        "Vap Poya"):                0.85,
    ("Fish Curry",        "Il Poya"):                 0.85,
    ("Fish Curry",        "Unduvap Poya"):            0.85,
    ("Fish Curry",        "Christmas"):               1.50,  # fish on Christmas
    ("Fish Curry",        "Good Friday"):             1.40,  # fish on Good Friday — Catholics eat fish
    ("Fish Curry",        "Sinhala & Tamil New Year"):1.25,  # fish eaten during Avurudu but not a 2.20 spike

    # Egg / veg items boost on Poya
    ("Egg Roti",          "Vesak Full Moon"):         1.35,
    ("Egg Roti",          "Vesak Holiday"):           1.25,
    ("Egg Roti",          "Poson Poya"):              1.15,

    # Hoppers / String Hoppers — traditional on Vesak & New Year
    ("Hoppers",           "Vesak Full Moon"):         1.50,
    ("Hoppers",           "Vesak Holiday"):           1.40,
    ("Hoppers",           "Poson Poya"):              1.20,
    ("Hoppers",           "Sinhala & Tamil New Year"):1.60,
    ("Hoppers",           "Sinhala New Year Day 2"):  1.45,
    ("Hoppers",           "Thai Pongal"):             1.30,
    ("Hoppers",           "Esala Poya"):              1.20,

    ("String Hoppers",    "Vesak Full Moon"):         1.45,
    ("String Hoppers",    "Vesak Holiday"):           1.35,
    ("String Hoppers",    "Sinhala & Tamil New Year"):1.55,
    ("String Hoppers",    "Sinhala New Year Day 2"):  1.40,
    ("String Hoppers",    "Poson Poya"):              1.20,
    ("String Hoppers",    "Thai Pongal"):             1.25,

    ("Pittu",             "Vesak Full Moon"):         1.30,
    ("Pittu",             "Sinhala & Tamil New Year"):1.35,
    ("Pittu",             "Thai Pongal"):             1.25,

    # Rice & Curry — always moderate on holidays
    ("Rice & Curry",      "Sinhala & Tamil New Year"):1.30,
    ("Rice & Curry",      "Sinhala New Year Day 2"):  1.25,
    ("Rice & Curry",      "Vesak Full Moon"):         1.25,
    ("Rice & Curry",      "Vesak Holiday"):           1.20,
    ("Rice & Curry",      "Eid ul Fitr"):             1.40,
    ("Rice & Curry",      "Eid ul Adha"):             1.35,
    ("Rice & Curry",      "Thai Pongal"):             1.30,
    ("Rice & Curry",      "Deepavali"):               1.25,
    ("Rice & Curry",      "Christmas"):               1.20,
    ("Rice & Curry",      "New Year Eve"):            1.20,
    ("Rice & Curry",      "Independence Day"):        1.15,

    # Kottu — popular late-night / party food
    ("Kottu",             "New Year Eve"):            1.50,
    ("Kottu",             "Christmas Eve"):           1.35,
    ("Kottu",             "Day Before Eid ul Fitr"):  1.30,
    ("Kottu",             "Independence Day"):        1.20,
    ("Kottu",             "Sinhala & Tamil New Year"):0.95,  # Avurudu: families eat traditional food at home, not street kottu
    ("Kottu",             "Deepavali"):               1.20,
    ("Kottu",             "Vesak Full Moon"):         0.75,  # no late-night
    ("Kottu",             "Vesak Holiday"):           0.80,
    ("Kottu",             "Good Friday"):             0.85,

    # Lamprais — Dutch-Burgher/Catholic dish, spikes on Christmas/New Year
    ("Lamprais",          "Christmas"):               1.60,
    ("Lamprais",          "Christmas Eve"):           1.45,
    ("Lamprais",          "New Year Eve"):            1.40,
    ("Lamprais",          "New Year Day"):            1.30,
    ("Lamprais",          "Good Friday"):             0.65,  # FIXED: contains meat — Catholics abstain on Good Friday
    ("Lamprais",          "Vesak Full Moon"):         0.55,  # heavy meat dish on Buddhist vegetarian day
    ("Lamprais",          "Vesak Holiday"):           0.60,
    ("Lamprais",          "Poson Poya"):              0.75,
    ("Lamprais",          "Independence Day"):        1.20,

    # Short Eats — snacks popular on national holidays
    ("Short Eats",        "Sinhala & Tamil New Year"):1.40,
    ("Short Eats",        "Sinhala New Year Day 2"):  1.30,
    ("Short Eats",        "Independence Day"):        1.25,
    ("Short Eats",        "May Day"):                 1.20,
    ("Short Eats",        "Vesak Full Moon"):         1.35,
    ("Short Eats",        "Vesak Holiday"):           1.25,
    ("Short Eats",        "Thai Pongal"):             1.20,
    ("Short Eats",        "Deepavali"):               1.15,

    # Tea / Coffee — steady or up on Poya days (pilgrims)
    ("Tea / Coffee",      "Vesak Full Moon"):         1.40,
    ("Tea / Coffee",      "Vesak Holiday"):           1.30,
    ("Tea / Coffee",      "Poson Poya"):              1.25,
    ("Tea / Coffee",      "Sinhala & Tamil New Year"):1.20,
    ("Tea / Coffee",      "Independence Day"):        1.15,
    ("Tea / Coffee",      "Christmas"):               1.20,
    ("Tea / Coffee",      "New Year Eve"):            1.25,
    ("Tea / Coffee",      "Good Friday"):             1.15,

    # Juice — refreshing, up on hot outdoor events
    ("Juice",             "Sinhala & Tamil New Year"):1.35,
    ("Juice",             "Sinhala New Year Day 2"):  1.25,
    ("Juice",             "Independence Day"):        1.20,
    ("Juice",             "May Day"):                 1.20,
    ("Juice",             "Thai Pongal"):             1.25,
    ("Juice",             "Deepavali"):               1.20,
    ("Juice",             "Vesak Full Moon"):         1.30,

    # Fried Rice — popular on family holidays
    ("Fried Rice",        "Sinhala & Tamil New Year"):1.35,
    ("Fried Rice",        "Independence Day"):        1.15,
    ("Fried Rice",        "Christmas"):               1.25,
    ("Fried Rice",        "Eid ul Fitr"):             1.30,
    ("Fried Rice",        "Deepavali"):               1.20,
    ("Fried Rice",        "Vesak Full Moon"):         1.10,

    # Noodles — popular on Eid / Muslim festivities
    ("Noodles",           "Eid ul Fitr"):             1.40,
    ("Noodles",           "Eid ul Adha"):             1.30,
    ("Noodles",           "Thai Pongal"):             1.00,  # FIXED: noodles have no cultural link to Pongal
    ("Noodles",           "Deepavali"):               1.10,

    # Roti — everyday item, slight boost on Muslim holidays
    ("Roti",              "Eid ul Fitr"):             1.35,
    ("Roti",              "Eid ul Adha"):             1.25,
    ("Roti",              "Milad-Un-Nabi"):           1.20,
    ("Roti",              "Vesak Full Moon"):         1.15,
    ("Roti",              "Sinhala & Tamil New Year"):1.00,  # FIXED: roti is not an Avurudu traditional food
}

# ═══════════════════════════════════════════════════════════════
# PRE-HOLIDAY ITEM BOOSTS (day before a major holiday)
# Restaurants are packed the evening before
# ═══════════════════════════════════════════════════════════════

PRE_HOLIDAY_ITEMS = {
    "Kottu":           1.30,
    "Fried Rice":      1.20,
    "Short Eats":      1.25,
    "Rice & Curry":    1.15,
    "Tea / Coffee":    1.15,
    "Juice":           1.10,
    "Devilled Chicken":1.20,
    "Noodles":         1.15,
    "Roti":            1.10,
}

# ═══════════════════════════════════════════════════════════════
# POST-HOLIDAY REBOUND (day after a major holiday)
# ═══════════════════════════════════════════════════════════════

POST_HOLIDAY_ITEMS = {
    "Kottu":           1.15,
    "Short Eats":      1.10,
    "Tea / Coffee":    1.10,
    "Rice & Curry":    1.08,
}

# ═══════════════════════════════════════════════════════════════
# WEATHER EXTREMES
# ═══════════════════════════════════════════════════════════════

WEATHER_RULES = {
    "extreme_rain":  {"mm": 40,   "factor": 0.65},
    "heavy_rain":    {"mm": 20,   "factor": 0.82},
    "moderate_rain": {"mm": 10,   "factor": 0.91},
    "very_hot":      {"temp": 35, "factor": 0.90},
    "hot":           {"temp": 33, "factor": 0.95},
}

# ═══════════════════════════════════════════════════════════════
# TOURIST LOCATION PEAK SEASON
# ═══════════════════════════════════════════════════════════════

TOURIST_RULES = {
    "Negombo": {"peak_months": [12, 1, 2, 3],      "factor": 1.15},
    "Galle":   {"peak_months": [12, 1, 2, 3],      "factor": 1.10},
    "Kandy":   {"peak_months": [7, 8, 9],           "factor": 1.08},  # Esala Perahera period
    "Jaffna":  {"peak_months": [7, 8],              "factor": 1.06},
}

# Ramadan month — overall demand drop (fasting during day, spike in evenings)
# The evening spike is captured elsewhere; this adjusts the overall daily average
RAMADAN_FACTOR = {
    "Rice & Curry":    0.85,
    "Short Eats":      0.80,
    "Tea / Coffee":    0.85,
    "Kottu":           0.80,
    # After iftar spike items:
    "Roti":            1.30,
    "Noodles":         1.25,
    "Fried Rice":      1.20,
}


class RuleEngine:

    def __init__(self, verbose=False):
        self.verbose   = verbose
        self.rules_log = []

    def _log(self, rule, factor):
        if self.verbose:
            print(f"  [RULE] {rule:<55} × {factor:.2f}")
        self.rules_log.append({"rule": rule, "factor": factor})

    def adjust(self, base_prediction, date, item,
               location="Colombo", rainfall_mm=0, temperature=30,
               holiday_name="None", is_pre_holiday=0, is_post_holiday=0,
               is_ramadan=0):

        self.rules_log = []
        factor = 1.0

        if isinstance(date, str):
            d = datetime.strptime(date, "%Y-%m-%d")
        elif isinstance(date, pd.Timestamp):
            d = date.to_pydatetime()
        else:
            d = date

        month = d.month

        # ── 1. Item × Holiday (highest priority, most specific) ──────
        item_key = (item, holiday_name)
        if item_key in ITEM_HOLIDAY_RULES:
            f = ITEM_HOLIDAY_RULES[item_key]
            self._log(f"Item-holiday override ({item} × {holiday_name})", f)
            factor *= f

        # ── 2. General holiday multiplier (if no item-specific rule) ─
        elif holiday_name != "None" and holiday_name in HOLIDAY_MULTIPLIER:
            f = HOLIDAY_MULTIPLIER[holiday_name]
            self._log(f"Holiday boost ({holiday_name})", f)
            factor *= f

        # ── 3. Pre-holiday evening rush ───────────────────────────────
        if is_pre_holiday:
            item_f = PRE_HOLIDAY_ITEMS.get(item, 1.10)  # default +10%
            self._log(f"Pre-holiday rush ({item})", item_f)
            factor *= item_f

        # ── 4. Post-holiday rebound ───────────────────────────────────
        if is_post_holiday:
            item_f = POST_HOLIDAY_ITEMS.get(item, 1.05)  # default +5%
            self._log(f"Post-holiday rebound ({item})", item_f)
            factor *= item_f

        # ── 5. Ramadan period ─────────────────────────────────────────
        if is_ramadan and item in RAMADAN_FACTOR:
            f = RAMADAN_FACTOR[item]
            self._log(f"Ramadan period ({item})", f)
            factor *= f

        # ── 6. Extreme weather ────────────────────────────────────────
        if rainfall_mm >= WEATHER_RULES["extreme_rain"]["mm"]:
            f = WEATHER_RULES["extreme_rain"]["factor"]
            self._log("Extreme rain (≥40mm) — stay-at-home", f)
            factor *= f
        elif rainfall_mm >= WEATHER_RULES["heavy_rain"]["mm"]:
            f = WEATHER_RULES["heavy_rain"]["factor"]
            self._log("Heavy rain (≥20mm)", f)
            factor *= f
        elif rainfall_mm >= WEATHER_RULES["moderate_rain"]["mm"]:
            f = WEATHER_RULES["moderate_rain"]["factor"]
            self._log("Moderate rain (≥10mm)", f)
            factor *= f

        if temperature >= WEATHER_RULES["very_hot"]["temp"]:
            f = WEATHER_RULES["very_hot"]["factor"]
            self._log("Very hot (≥35°C) — foot traffic drops", f)
            factor *= f
        elif temperature >= WEATHER_RULES["hot"]["temp"]:
            f = WEATHER_RULES["hot"]["factor"]
            self._log("Hot (≥33°C)", f)
            factor *= f

        # ── 7. Tourist season ─────────────────────────────────────────
        if location in TOURIST_RULES:
            tr = TOURIST_RULES[location]
            if month in tr["peak_months"]:
                self._log(f"Tourist season ({location}, month {month})", tr["factor"])
                factor *= tr["factor"]

        adjusted = max(int(round(base_prediction * factor)), 0)
        return {
            "base":     base_prediction,
            "factor":   round(factor, 3),
            "adjusted": adjusted,
            "rules":    self.rules_log.copy(),
        }

    def adjust_batch(self, df, base_col="lgbm_prediction"):
        results = []
        for _, row in df.iterrows():
            r = self.adjust(
                base_prediction = row[base_col],
                date            = row["date"],
                item            = row["item"],
                location        = row.get("location", "Colombo"),
                rainfall_mm     = row.get("rainfall_mm", 0),
                temperature     = row.get("temperature", 30),
                holiday_name    = row.get("holiday_name", "None"),
                is_pre_holiday  = row.get("is_pre_holiday", 0),
                is_post_holiday = row.get("is_post_holiday", 0),
            )
            results.append(r["adjusted"])
        df = df.copy()
        df["rule_adjusted"] = results
        return df


if __name__ == "__main__":
    engine = RuleEngine(verbose=True)

    tests = [
        (40, "2024-05-23", "Devilled Chicken", "Colombo",  0, 29, "Vesak Full Moon",             "expect ~0.40"),
        (40, "2024-05-23", "Hoppers",          "Colombo",  0, 29, "Vesak Full Moon",             "expect ~1.50"),
        (70, "2024-12-25", "Lamprais",         "Negombo",  0, 29, "Christmas",                  "expect ~1.60×tourist"),
        (80, "2024-06-15", "Rice & Curry",     "Colombo", 45, 28, "None",                        "extreme rain"),
        (60, "2025-04-13", "Kottu",            "Colombo",  0, 30, "Sinhala & Tamil New Year",   "expect ~1.25"),
        (60, "2024-12-31", "Kottu",            "Colombo",  0, 30, "New Year Eve",               "expect ~1.50"),
        (50, "2024-04-13", "Rice & Curry",     "Colombo",  0, 32, "Sinhala & Tamil New Year",   "expect ~1.30×hot"),
        (60, "2024-11-01", "Devilled Chicken", "Colombo",  0, 30, "Deepavali",                  "no specific rule → general 1.60"),
        (60, "2025-04-13", "Hoppers",          "Kandy",    0, 30, "Sinhala & Tamil New Year",   "item+location"),
        (80, "2024-12-25", "Fish Curry",       "Galle",    0, 28, "Christmas",                  "fish on Christmas+tourist"),
    ]

    print("=" * 75)
    for args in tests:
        base, date, item, loc, rain, temp, hol, note = args
        r = engine.adjust(base, date, item, loc, rain, temp, hol)
        print(f"\n[{note}]  {item} on {hol}")
        print(f"  Base: {base} → Adjusted: {r['adjusted']} (×{r['factor']})")
        for rule in r['rules']:
            print(f"    → {rule['rule']}  ×{rule['factor']}")
    print("=" * 75)

