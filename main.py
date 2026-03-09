"""
main.py — FastAPI Backend
AI-Driven Demand Forecasting System for Sri Lankan Restaurants
Run: uvicorn main:app --reload
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
import pandas as pd
import numpy as np
import sys, os

sys.path.append(os.path.dirname(__file__))
from src.hybrid_forecaster import HybridForecaster
from src.rule_engine import RuleEngine
from src.ai import AI
from src.nasa_weather import fetch_nasa_weather, fetch_nasa_weather_range, LOCATION_COORDS

# ── Init App ──────────────────────────────────────
app = FastAPI(
    title="🍛 Restaurant Demand Forecasting API",
    description="AI-powered demand forecasting for Sri Lankan restaurants",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Load Model Once at Startup ────────────────────
forecaster = HybridForecaster(
    model_path  ="models/lgbm_model.pkl",
    config_path ="data/processed/feature_list.json",
    verbose=False
)

rule_engine = RuleEngine(verbose=False)

# Load data for analytics endpoints
sales_df    = pd.read_csv("data/raw/sales_data.csv", parse_dates=["date"])
calendar_df = pd.read_csv("data/external/sl_cultural_calendar.csv", parse_dates=["date"])
weather_df  = pd.read_csv("data/external/weather_data.csv", parse_dates=["date"])
forecast_df = pd.read_csv("outputs/forecasts/final_forecast.csv", parse_dates=["date"])

print("✅ All data & model loaded successfully")

# ── Init AI ──────────────────────────────────────
try:
    ai = AI()
except Exception as _e:
    print(f"⚠️  AI init failed: {_e} — AI endpoints will return 503")
    ai = None

# ── Pydantic Models ───────────────────────────────
class PredictRequest(BaseModel):
    date:         str
    item:         str
    location:     str
    rainfall_mm:  Optional[float] = 0
    temperature:  Optional[float] = 30
    holiday_name: Optional[str]   = "None"
    lag_7:        Optional[float] = None

class BatchPredictRequest(BaseModel):
    restaurant_id: str
    date_from:     str
    date_to:       str

class ChatRequest(BaseModel):
    messages: List[dict]
    context:  Optional[dict] = None

class ExplainRequest(BaseModel):
    prediction: dict


# ── Routes ────────────────────────────────────────

@app.get("/")
def root():
    return {
        "message":  "🍛 Restaurant Demand Forecasting API",
        "version":  "1.0.0",
        "status":   "running",
        "endpoints": [
            "/predict",
            "/predict/batch",
            "/analytics/summary",
            "/analytics/restaurants",
            "/analytics/items",
            "/analytics/holidays",
            "/forecast/results",
            "/model/info",
            "/calendar",
            "/ai/chat",
            "/ai/insights",
            "/ai/explain",
            "/ai/recommend",
        ]
    }


@app.get("/health")
def health():
    return {"status": "ok", "model": "LightGBM + RuleEngine"}


# ── Prediction Endpoints ──────────────────────────

@app.post("/predict")
def predict_single(req: PredictRequest):
    """Predict demand for a single item on a specific date."""
    try:
        result = forecaster.predict_single(
            date         = req.date,
            item         = req.item,
            location     = req.location,
            rainfall_mm  = req.rainfall_mm,
            temperature  = req.temperature,
            holiday_name = req.holiday_name,
            lag_7        = req.lag_7,
        )
        return {
            "status":         "success",
            "date":           result["date"],
            "item":           result["item"],
            "location":       result["location"],
            "ml_prediction":  result["ml_prediction"],
            "rule_factor":    result["rule_factor"],
            "final_forecast": result["final_forecast"],
            "rules_applied":  result["rules_applied"],
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/predict/quick")
def predict_quick(date: str, item: str, location: str,
                  rainfall_mm: float = 0, temperature: float = 30,
                  holiday_name: str = "None"):
    """Quick GET prediction — easy to test in browser."""
    try:
        result = forecaster.predict_single(
            date=date, item=item, location=location,
            rainfall_mm=rainfall_mm, temperature=temperature,
            holiday_name=holiday_name
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── Analytics Endpoints ───────────────────────────

@app.get("/analytics/summary")
def analytics_summary():
    """Overall dataset summary."""
    return {
        "total_records":    int(len(sales_df)),
        "restaurants":      int(sales_df["restaurant"].nunique()),
        "menu_items":       int(sales_df["item"].nunique()),
        "date_from":        str(sales_df["date"].min().date()),
        "date_to":          str(sales_df["date"].max().date()),
        "total_revenue_lkr":float(sales_df["revenue_lkr"].sum()),
        "avg_daily_sales":  float(sales_df["quantity_sold"].mean().round(2)),
        "holiday_boost_pct":float(round(
            (sales_df[sales_df["is_holiday"]==1]["quantity_sold"].mean() /
             sales_df[sales_df["is_holiday"]==0]["quantity_sold"].mean() - 1) * 100, 1
        )),
    }


@app.get("/analytics/restaurants")
def analytics_restaurants():
    """Revenue and quantity per restaurant."""
    result = (
        sales_df.groupby("restaurant")
        .agg(
            total_revenue   =("revenue_lkr",   "sum"),
            total_qty       =("quantity_sold",  "sum"),
            avg_daily_sales =("quantity_sold",  "mean"),
            location        =("location",       "first"),
        )
        .round(2)
        .reset_index()
        .to_dict(orient="records")
    )
    return {"restaurants": result}


@app.get("/analytics/items")
def analytics_items():
    """Top items by revenue and quantity."""
    result = (
        sales_df.groupby("item")
        .agg(
            total_revenue=("revenue_lkr",  "sum"),
            total_qty    =("quantity_sold", "sum"),
            avg_qty      =("quantity_sold", "mean"),
        )
        .round(2)
        .sort_values("total_revenue", ascending=False)
        .reset_index()
        .to_dict(orient="records")
    )
    return {"items": result}


@app.get("/analytics/holidays")
def analytics_holidays():
    """Sales impact per holiday event."""
    normal_avg = sales_df[sales_df["is_holiday"]==0]["quantity_sold"].mean()
    holiday_df = (
        sales_df[sales_df["is_holiday"]==1]
        .groupby("holiday_name")["quantity_sold"]
        .mean()
        .reset_index()
    )
    holiday_df["vs_normal_pct"] = ((holiday_df["quantity_sold"] / normal_avg) - 1) * 100
    holiday_df = holiday_df.round(2).sort_values("quantity_sold", ascending=False)
    return {
        "normal_day_avg": round(float(normal_avg), 2),
        "holidays":       holiday_df.to_dict(orient="records")
    }


@app.get("/analytics/daily")
def analytics_daily(restaurant: Optional[str] = None, item: Optional[str] = None):
    """Daily sales trend — optionally filter by restaurant or item."""
    df = sales_df.copy()
    if restaurant:
        df = df[df["restaurant"] == restaurant]
    if item:
        df = df[df["item"] == item]

    daily = (
        df.groupby("date")["quantity_sold"].sum()
        .reset_index()
        .rename(columns={"quantity_sold": "total_qty"})
    )
    daily["date"] = daily["date"].astype(str)
    return {"daily_sales": daily.to_dict(orient="records")}


@app.get("/analytics/weekly_pattern")
def analytics_weekly():
    """Average sales by day of week."""
    day_names = ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"]
    result = (
        sales_df.groupby("day_of_week")["quantity_sold"]
        .mean().round(2).reset_index()
    )
    result["day_name"] = result["day_of_week"].apply(lambda x: day_names[x])
    return {"weekly_pattern": result.to_dict(orient="records")}


@app.get("/analytics/monthly_pattern")
def analytics_monthly():
    """Average sales by month."""
    month_names = ["","Jan","Feb","Mar","Apr","May","Jun",
                   "Jul","Aug","Sep","Oct","Nov","Dec"]
    result = (
        sales_df.groupby("month")["quantity_sold"]
        .mean().round(2).reset_index()
    )
    result["month_name"] = result["month"].apply(lambda x: month_names[x])
    return {"monthly_pattern": result.to_dict(orient="records")}


# ── Forecast Results ──────────────────────────────

@app.get("/forecast/results")
def forecast_results(restaurant: Optional[str] = None, item: Optional[str] = None):
    """Return saved forecast results from evaluation."""
    df = forecast_df.copy()
    if restaurant:
        df = df[df["restaurant"] == restaurant]
    if item:
        df = df[df["item"] == item]
    df["date"] = df["date"].astype(str)
    df["holiday_name"] = df["holiday_name"].fillna("")
    return {
        "count":   len(df),
        "results": df.head(100).to_dict(orient="records")
    }


@app.get("/forecast/accuracy")
def forecast_accuracy():
    """Model accuracy metrics from saved forecasts."""
    actual      = forecast_df["quantity_sold"].values
    lgbm_preds  = forecast_df["lgbm_prediction"].values
    hybrid_preds= forecast_df["hybrid_prediction"].values
    baseline    = forecast_df["lgbm_prediction"].values  # approximate

    def mape(a, p):
        return float(round(np.mean(np.abs((a - p) / (a + 1e-5))) * 100, 2))

    return {
        "lightgbm": {
            "mape":     mape(actual, lgbm_preds),
            "accuracy": round(100 - mape(actual, lgbm_preds), 2),
        },
        "hybrid": {
            "mape":     mape(actual, hybrid_preds),
            "accuracy": round(100 - mape(actual, hybrid_preds), 2),
        }
    }


# ── Model Info ────────────────────────────────────

@app.get("/model/info")
def model_info():
    """Model details and feature list."""
    import json
    with open("models/model_metadata.json") as f:
        meta = json.load(f)
    return meta


@app.get("/weather")
def get_weather(date: str, location: str):
    """
    Return temperature and rainfall for a given date and location.
    Priority: 1) NASA POWER API  2) Local historical CSV  3) Monthly average.
    """
    # 1. Try NASA POWER (real satellite-derived data)
    nasa = fetch_nasa_weather(date, location)
    if nasa:
        return {
            "date":        date,
            "location":    location,
            **nasa,
        }

    # 2. Try exact match in local CSV
    row = weather_df[
        (weather_df["date"] == pd.Timestamp(date)) &
        (weather_df["location"] == location)
    ]
    if not row.empty:
        r = row.iloc[0]
        return {
            "date":        date,
            "location":    location,
            "temperature": round(float(r["temperature"]), 1),
            "rainfall_mm": round(float(r["rainfall_mm"]), 1),
            "humidity_pct":round(float(r["humidity_pct"]), 1),
            "condition":   str(r["condition"]),
            "source":      "historical_csv",
        }

    # 3. Fall back to monthly climatological average from CSV
    try:
        month = pd.Timestamp(date).month
        avg = weather_df[
            (weather_df["location"] == location) &
            (weather_df["date"].dt.month == month)
        ].mean(numeric_only=True)
        return {
            "date":        date,
            "location":    location,
            "temperature": round(float(avg["temperature"]), 1),
            "rainfall_mm": round(float(avg["rainfall_mm"]), 1),
            "humidity_pct":round(float(avg["humidity_pct"]), 1),
            "condition":   "Estimated (monthly avg)",
            "source":      "monthly_avg",
        }
    except Exception:
        return {
            "date": date, "location": location,
            "temperature": 30.0, "rainfall_mm": 0.0, "humidity_pct": 75.0,
            "condition": "Unknown", "source": "default",
        }


@app.get("/weather/range")
def get_weather_range(location: str, date_from: str, date_to: str):
    """
    Fetch a date-range of weather from NASA POWER API.
    Falls back to local CSV for any missing dates.
    """
    records = fetch_nasa_weather_range(date_from, date_to, location)
    if not records:
        # Fall back: return CSV slice
        mask = (
            (weather_df["location"] == location) &
            (weather_df["date"] >= pd.Timestamp(date_from)) &
            (weather_df["date"] <= pd.Timestamp(date_to))
        )
        df_slice = weather_df[mask].copy()
        df_slice["date"]   = df_slice["date"].astype(str)
        df_slice["source"] = "historical_csv"
        records = df_slice[["date","location","temperature","rainfall_mm",
                             "humidity_pct","condition","source"]].to_dict(orient="records")
    return {
        "location":   location,
        "date_from":  date_from,
        "date_to":    date_to,
        "count":      len(records),
        "weather":    records,
    }


@app.get("/weather/locations")
def get_weather_locations():
    """List all locations supported by NASA POWER integration."""
    return {"locations": list(LOCATION_COORDS.keys())}


@app.get("/calendar")
def get_calendar():
    """Sri Lankan cultural calendar with multipliers."""
    cal = calendar_df.copy()
    cal["date"] = cal["date"].astype(str)
    return {"holidays": cal.to_dict(orient="records")}


@app.get("/calendar/lookup")
def calendar_lookup(date: str):
    """
    Look up Sri Lankan holiday/event for a specific date.
    Returns holiday_name, multiplier, impact_level if it's a holiday,
    or {holiday_name: 'None'} for normal days.
    """
    try:
        ts = pd.Timestamp(date)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid date format, use YYYY-MM-DD")

    row = calendar_df[calendar_df["date"] == ts]
    if row.empty:
        return {"date": date, "holiday_name": "None", "is_holiday": False}

    r = row.iloc[0]
    return {
        "date":         date,
        "holiday_name": str(r["event_name"]),
        "multiplier":   float(r["multiplier"]),
        "impact_level": str(r["impact_level"]),
        "is_holiday":   True,
    }


@app.get("/menu/items")
def get_menu_items():
    """List all available menu items."""
    return {"items": sorted(sales_df["item"].unique().tolist())}


@app.get("/restaurants")
def get_restaurants():
    """List all restaurants."""
    result = (
        sales_df[["restaurant_id","restaurant","location"]]
        .drop_duplicates()
        .to_dict(orient="records")
    )
    return {"restaurants": result}


# ── AI Endpoints ──────────────────────────────────

def _ai_check():
    if not ai:
        raise HTTPException(status_code=503,
            detail="AI service unavailable — set AI_API_KEY in .env")


@app.post("/ai/chat")
def ai_chat(req: ChatRequest):
    """Chat with the AI assistant about restaurant data."""
    _ai_check()
    reply = ai.chat(req.messages, context=req.context)
    return {"reply": reply}


@app.post("/ai/insights")
def ai_insights():
    """Generate AI-powered business insights from sales data."""
    _ai_check()
    summary = {
        "total_records":    int(len(sales_df)),
        "restaurants":      int(sales_df["restaurant"].nunique()),
        "top_items":        sales_df.groupby("item")["quantity_sold"]
                                .mean().sort_values(ascending=False)
                                .head(5).round(1).to_dict(),
        "revenue_by_location": sales_df.groupby("location")["revenue_lkr"]
                                .sum().round(0).to_dict(),
        "holiday_boost_pct": float(round(
            (sales_df[sales_df["is_holiday"]==1]["quantity_sold"].mean() /
             sales_df[sales_df["is_holiday"]==0]["quantity_sold"].mean() - 1) * 100, 1
        )),
        "weekly_pattern":   sales_df.groupby("day_of_week")["quantity_sold"]
                                .mean().round(1).to_dict(),
    }
    insights = ai.generate_insights(summary)
    return {"insights": insights}


@app.post("/ai/explain")
def ai_explain(req: ExplainRequest):
    """Explain a forecast prediction in plain language."""
    _ai_check()
    explanation = ai.explain_prediction(req.prediction)
    return {"explanation": explanation}


@app.get("/ai/recommend")
def ai_recommend(location: Optional[str] = "Colombo"):
    """Get AI operational recommendations for a location."""
    _ai_check()
    loc_df = sales_df[sales_df["location"] == location] \
             if location in sales_df["location"].values else sales_df
    summary = {
        "location":       location,
        "avg_daily_qty":  float(round(loc_df["quantity_sold"].mean(), 1)),
        "top_items":      loc_df.groupby("item")["quantity_sold"]
                              .mean().sort_values(ascending=False)
                              .head(5).round(1).to_dict(),
        "avg_revenue_lkr":float(round(loc_df["revenue_lkr"].mean(), 0)),
    }
    today = pd.Timestamp.now().strftime("%Y-%m-%d")
    recommendations = ai.generate_recommendations(summary, today)
    return {"recommendations": recommendations, "location": location}
