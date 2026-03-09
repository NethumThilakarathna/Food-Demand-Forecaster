import pandas as pd
import numpy as np

np.random.seed(42)

# ─────────────────────────────────────────────
# CONFIG
# ─────────────────────────────────────────────
DATE_START = "2022-01-01"
DATE_END   = "2024-12-31"

RESTAURANTS = [
    {"id": "R01", "name": "Colombo Diner",    "location": "Colombo",    "capacity": 80},
    {"id": "R02", "name": "Kandy Kitchen",    "location": "Kandy",      "capacity": 60},
    {"id": "R03", "name": "Galle Road Eats",  "location": "Galle",   "capacity": 50},
    {"id": "R04", "name": "Negombo Sea Bites","location": "Negombo", "capacity": 70},
]

MENU_ITEMS = [
    {"item": "Rice & Curry",      "base_price": 350, "base_qty": 80},
    {"item": "Kottu",             "base_price": 450, "base_qty": 60},
    {"item": "Hoppers",           "base_price": 200, "base_qty": 70},
    {"item": "Fried Rice",        "base_price": 400, "base_qty": 50},
    {"item": "String Hoppers",    "base_price": 180, "base_qty": 55},
    {"item": "Noodles",           "base_price": 380, "base_qty": 45},
    {"item": "Devilled Chicken",  "base_price": 550, "base_qty": 40},
    {"item": "Fish Curry",        "base_price": 420, "base_qty": 50},
    {"item": "Egg Roti",          "base_price": 250, "base_qty": 65},
    {"item": "Lamprais",          "base_price": 600, "base_qty": 30},
    {"item": "Pittu",             "base_price": 160, "base_qty": 60},
    {"item": "Roti",              "base_price": 120, "base_qty": 75},
    {"item": "Short Eats",        "base_price": 100, "base_qty": 90},
    {"item": "Juice",             "base_price": 150, "base_qty": 85},
    {"item": "Tea / Coffee",      "base_price": 80,  "base_qty": 120},
]

# ─────────────────────────────────────────────
# SRI LANKAN HOLIDAYS (3 years)
# ─────────────────────────────────────────────
SL_HOLIDAYS = {
    # 2022
    "2022-01-14": ("Thai Pongal",               1.5),
    "2022-02-04": ("Independence Day",           1.3),
    "2022-04-13": ("Sinhala & Tamil New Year",   2.2),
    "2022-04-14": ("Sinhala New Year Day 2",     2.0),
    "2022-05-15": ("Vesak Full Moon",            1.9),
    "2022-05-16": ("Vesak Holiday",              1.8),
    "2022-06-14": ("Poson Poya",                 1.4),
    "2022-10-05": ("Vap Poya",                   1.3),
    "2022-10-24": ("Deepavali",                  1.6),
    "2022-12-25": ("Christmas",                  1.7),
    "2022-12-31": ("New Year Eve",               1.9),
    # 2023
    "2023-01-14": ("Thai Pongal",               1.5),
    "2023-02-04": ("Independence Day",           1.3),
    "2023-04-13": ("Sinhala & Tamil New Year",   2.2),
    "2023-04-14": ("Sinhala New Year Day 2",     2.0),
    "2023-05-05": ("Vesak Full Moon",            1.9),
    "2023-05-06": ("Vesak Holiday",              1.8),
    "2023-06-03": ("Poson Poya",                 1.4),
    "2023-11-12": ("Deepavali",                  1.6),
    "2023-12-25": ("Christmas",                  1.7),
    "2023-12-31": ("New Year Eve",               1.9),
    # 2024
    "2024-01-15": ("Thai Pongal",               1.5),
    "2024-02-04": ("Independence Day",           1.3),
    "2024-04-13": ("Sinhala & Tamil New Year",   2.2),
    "2024-04-14": ("Sinhala New Year Day 2",     2.0),
    "2024-05-23": ("Vesak Full Moon",            1.9),
    "2024-05-24": ("Vesak Holiday",              1.8),
    "2024-06-21": ("Poson Poya",                 1.4),
    "2024-11-01": ("Deepavali",                  1.6),
    "2024-12-25": ("Christmas",                  1.7),
    "2024-12-31": ("New Year Eve",               1.9),
}

# ─────────────────────────────────────────────
# 1. SALES DATA
# ─────────────────────────────────────────────
dates = pd.date_range(start=DATE_START, end=DATE_END, freq="D")
rows  = []

for rest in RESTAURANTS:
    for date in dates:
        date_str    = str(date.date())
        dow         = date.dayofweek          # 0=Mon 6=Sun
        month       = date.month
        is_weekend  = int(dow in [5, 6])
        is_holiday  = int(date_str in SL_HOLIDAYS)
        holiday_name= SL_HOLIDAYS[date_str][0] if is_holiday else "None"
        multiplier  = SL_HOLIDAYS[date_str][1] if is_holiday else 1.0
        rainy_day   = int(np.random.rand() < 0.25)     # 25% chance rain

        # seasonal boost: Apr & Dec are peak months
        seasonal    = 1.3 if month in [4, 12] else (1.1 if month in [3, 11] else 1.0)
        # rain reduces footfall slightly
        rain_effect = 0.85 if rainy_day else 1.0
        # location capacity factor
        cap_factor  = rest["capacity"] / 80

        for item in MENU_ITEMS:
            base = item["base_qty"]
            qty  = int(
                base
                * multiplier
                * seasonal
                * rain_effect
                * cap_factor
                * (1.2 if is_weekend else 1.0)
                * np.random.uniform(0.85, 1.15)   # daily noise
            )
            revenue = qty * item["base_price"] * np.random.uniform(0.95, 1.05)

            rows.append({
                "date":         date_str,
                "restaurant_id":rest["id"],
                "restaurant":   rest["name"],
                "location":     rest["location"],
                "item":         item["item"],
                "quantity_sold":max(qty, 0),
                "revenue_lkr":  round(revenue, 0),
                "day_of_week":  dow,
                "month":        month,
                "is_weekend":   is_weekend,
                "is_holiday":   is_holiday,
                "holiday_name": holiday_name,
                "is_rainy_day": rainy_day,
            })

sales_df = pd.DataFrame(rows)
sales_df.to_csv("data/raw/sales_data.csv", index=False)
print(f"✅ sales_data.csv          → {len(sales_df):,} rows")

# ─────────────────────────────────────────────
# 2. WEATHER DATA
# ─────────────────────────────────────────────
weather_rows = []
for loc in ["Colombo", "Kandy", "Galle", "Negombo"]:
    for date in dates:
        month = date.month
        # Colombo wet season: May-Sep
        rain_prob = 0.5 if month in [5,6,7,8,9] else 0.2
        weather_rows.append({
            "date":        str(date.date()),
            "location":    loc,
            "temperature": round(np.random.uniform(26, 34), 1),
            "humidity_pct":round(np.random.uniform(60, 90), 1),
            "rainfall_mm": round(np.random.exponential(5) if np.random.rand() < rain_prob else 0, 1),
            "condition":   np.random.choice(["Sunny","Cloudy","Rainy"], p=[0.5, 0.25, 0.25])
        })

weather_df = pd.DataFrame(weather_rows)
weather_df.to_csv("data/external/weather_data.csv", index=False)
print(f"✅ weather_data.csv         → {len(weather_df):,} rows")

# ─────────────────────────────────────────────
# 3. CULTURAL CALENDAR
# ─────────────────────────────────────────────
cal_rows = []
for date_str, (name, mult) in SL_HOLIDAYS.items():
    cal_rows.append({
        "date":        date_str,
        "event_name":  name,
        "multiplier":  mult,
        "impact_level":"High" if mult >= 1.8 else "Medium"
    })

cal_df = pd.DataFrame(cal_rows).sort_values("date")
cal_df.to_csv("data/external/sl_cultural_calendar.csv", index=False)
print(f"✅ sl_cultural_calendar.csv → {len(cal_df)} events")

# ─────────────────────────────────────────────
# 4. SUPPLIER INVOICES
# ─────────────────────────────────────────────
INGREDIENTS = {
    "Rice & Curry":   ["Rice(kg)", "Chicken(kg)", "Vegetables(kg)"],
    "Kottu":          ["Roti(pcs)", "Egg(pcs)", "Chicken(kg)"],
    "Hoppers":        ["Rice Flour(kg)", "Coconut Milk(L)"],
    "Fried Rice":     ["Rice(kg)", "Egg(pcs)", "Vegetables(kg)"],
    "String Hoppers": ["Rice Flour(kg)", "Coconut Milk(L)"],
}
UNIT_COST = {
    "Rice(kg)":150, "Chicken(kg)":900, "Vegetables(kg)":200,
    "Roti(pcs)":25, "Egg(pcs)":30, "Rice Flour(kg)":180,
    "Coconut Milk(L)":120
}

inv_rows = []
weekly_dates = pd.date_range(start=DATE_START, end=DATE_END, freq="W")
for rest in RESTAURANTS:
    for date in weekly_dates:
        for ingredient, cost in UNIT_COST.items():
            qty = np.random.randint(5, 40)
            inv_rows.append({
                "date":          str(date.date()),
                "restaurant_id": rest["id"],
                "restaurant":    rest["name"],
                "ingredient":    ingredient,
                "quantity":      qty,
                "unit_cost_lkr": cost,
                "total_cost_lkr":qty * cost,
                "supplier":      np.random.choice(["FreshMart", "Lanka Supplies", "City Foods"])
            })

inv_df = pd.DataFrame(inv_rows)
inv_df.to_csv("data/raw/supplier_invoices.csv", index=False)
print(f"✅ supplier_invoices.csv    → {len(inv_df):,} rows")

# ─────────────────────────────────────────────
# SUMMARY
# ─────────────────────────────────────────────
print("\n📊 Dataset Summary:")
print(f"   Period       : {DATE_START} → {DATE_END} (3 years)")
print(f"   Restaurants  : {len(RESTAURANTS)}")
print(f"   Menu Items   : {len(MENU_ITEMS)}")
print(f"   Holidays     : {len(SL_HOLIDAYS)}")
print(f"   Total Sales  : {len(sales_df):,} records")
print(f"   Total Revenue: LKR {sales_df['revenue_lkr'].sum():,.0f}")
