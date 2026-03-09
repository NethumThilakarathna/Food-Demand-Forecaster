"""
hybrid_forecaster.py
Combines LightGBM predictions with Rule Engine adjustments.
Final Forecast = ML Prediction × Rule Adjustment Factor
"""

import pandas as pd
import numpy as np
import pickle
import json
import sys
import os

sys.path.append(os.path.dirname(__file__))
from rule_engine import RuleEngine
from ml_model import predict, mape


class HybridForecaster:
    """
    Full hybrid forecasting pipeline:
      1. Load trained LightGBM model
      2. Generate ML baseline predictions
      3. Apply Rule Engine adjustments
      4. Return final forecast

    Usage:
        forecaster = HybridForecaster()
        results = forecaster.forecast(df)
        print(results[['date','item','quantity_sold','final_forecast']])
    """

    def __init__(self, model_path="../models/lgbm_model.pkl",
                 config_path="../data/processed/feature_list.json",
                 verbose=False):

        with open(model_path, 'rb') as f:
            self.model = pickle.load(f)

        with open(config_path) as f:
            config = json.load(f)

        self.features    = config['features']
        self.target      = config['target']
        self.rule_engine = RuleEngine(verbose=verbose)

        print("[OK] HybridForecaster ready")
        print(f"   Features : {len(self.features)}")
        print(f"   Model    : LightGBM + Rule Engine")

    def forecast(self, df):
        """
        Run full hybrid forecast on a DataFrame.
        DataFrame must contain all feature columns.
        Returns df with added columns: ml_prediction, rule_factor, final_forecast
        """
        df = df.copy()

        # Step 1: ML prediction
        X = df[self.features]
        ml_preds = predict(self.model, X)
        df['ml_prediction'] = ml_preds

        # Step 2: Rule Engine adjustment
        rule_factors  = []
        final_forecasts = []

        for _, row in df.iterrows():
            result = self.rule_engine.adjust(
                base_prediction = row['ml_prediction'],
                date            = row['date'],
                item            = row['item'],
                location        = row.get('location', 'Colombo'),
                rainfall_mm     = row.get('rainfall_mm', 0),
                temperature     = row.get('temperature', 30),
                holiday_name    = row.get('holiday_name', 'None'),
                is_pre_holiday  = row.get('is_pre_holiday', 0),
                is_post_holiday = row.get('is_post_holiday', 0),
            )
            rule_factors.append(result['factor'])
            final_forecasts.append(result['adjusted'])

        df['rule_factor']    = rule_factors
        df['final_forecast'] = final_forecasts

        return df

    def evaluate(self, df):
        """Evaluate hybrid vs ML vs baseline on a labeled dataset."""
        df = self.forecast(df)
        y  = df[self.target].values

        baseline = df['lag_7'].values
        ml_preds = df['ml_prediction'].values
        hybrid   = df['final_forecast'].values

        results = {
            'baseline': {
                'mape':     round(mape(y, baseline), 2),
                'accuracy': round(100 - mape(y, baseline), 2),
            },
            'lightgbm': {
                'mape':     round(mape(y, ml_preds), 2),
                'accuracy': round(100 - mape(y, ml_preds), 2),
            },
            'hybrid': {
                'mape':     round(mape(y, hybrid), 2),
                'accuracy': round(100 - mape(y, hybrid), 2),
            },
        }

        print("\n" + "=" * 50)
        print("       HYBRID FORECASTER — EVALUATION")
        print("=" * 50)
        print(f"  {'Model':<25} {'MAPE':>8}  {'Accuracy':>10}")
        print(f"  {'-'*45}")
        for name, m in results.items():
            print(f"  {name:<25} {m['mape']:>7.2f}%  {m['accuracy']:>9.2f}%")
        print("=" * 50)

        return results, df

    # Label encodings derived from data/processed/features.csv
    _ITEM_ENC = {
        'Devilled Chicken': 0, 'Egg Roti': 1, 'Fish Curry': 2, 'Fried Rice': 3,
        'Hoppers': 4, 'Juice': 5, 'Kottu': 6, 'Lamprais': 7, 'Noodles': 8,
        'Pittu': 9, 'Rice & Curry': 10, 'Roti': 11, 'Short Eats': 12,
        'String Hoppers': 13, 'Tea / Coffee': 14,
    }
    _LOC_ENC = {'Colombo': 0, 'Kandy': 1, 'Galle': 2, 'Negombo': 3}
    _SEASON_ENC = {1: 0, 2: 0, 11: 0, 12: 0, 6: 1, 7: 1, 8: 1, 9: 2, 10: 2, 3: 3, 4: 3, 5: 3}
    # Per-item historical average demand (from data/raw/sales_data.csv)
    _ITEM_AVG = {
        'Devilled Chicken': 35.5, 'Egg Roti': 58.1, 'Fish Curry': 44.5,
        'Fried Rice': 44.6, 'Hoppers': 62.6, 'Juice': 76.2, 'Kottu': 53.4,
        'Lamprais': 26.6, 'Noodles': 40.0, 'Pittu': 53.5, 'Rice & Curry': 71.5,
        'Roti': 67.2, 'Short Eats': 80.6, 'String Hoppers': 49.1, 'Tea / Coffee': 107.7,
    }

    def predict_single(self, date, item, location,
                       rainfall_mm=0, temperature=30,
                       holiday_name="None",
                       lag_1=None, lag_7=None, lag_14=None, lag_30=None,
                       rolling_7d_avg=None):
        """
        Quick single-row prediction (for API/dashboard use).
        Returns final forecast quantity.
        """
        d = pd.Timestamp(date)
        item_avg = self._ITEM_AVG.get(item, 58.0)

        row = {
            'date':          d,
            'item':          item,
            'location':      location,
            'day_of_week':   d.dayofweek,
            'month':         d.month,
            'year':          d.year,
            'quarter':       d.quarter,
            'week_of_year':  d.isocalendar()[1],
            'day_of_month':  d.day,
            'is_weekend':    int(d.dayofweek in [5,6]),
            'is_month_start':int(d.is_month_start),
            'is_month_end':  int(d.is_month_end),
            'is_holiday':    int(holiday_name != 'None'),
            'multiplier':    1.0,
            'impact_enc':    0,
            'is_pre_holiday':0,
            'is_post_holiday':0,
            'temperature':   temperature,
            'humidity_pct':  75,
            'rainfall_mm':   rainfall_mm,
            'is_rainy':      int(rainfall_mm > 5),
            'is_hot':        int(temperature > 31),
            'is_humid':      0,
            'lag_1':         lag_1 or item_avg,
            'lag_7':         lag_7 or item_avg,
            'lag_14':        lag_14 or item_avg,
            'lag_30':        lag_30 or item_avg,
            'rolling_7d_avg': rolling_7d_avg or item_avg,
            'rolling_14d_avg':rolling_7d_avg or item_avg,
            'rolling_30d_avg':rolling_7d_avg or item_avg,
            'restaurant_enc': self._LOC_ENC.get(location, 0),
            'item_enc':       self._ITEM_ENC.get(item, 0),
            'season_enc':     self._SEASON_ENC.get(d.month, 0),
        }

        X = pd.DataFrame([row])[self.features]
        ml_pred = float(predict(self.model, X)[0])

        result = self.rule_engine.adjust(
            base_prediction = ml_pred,
            date            = date,
            item            = item,
            location        = location,
            rainfall_mm     = rainfall_mm,
            temperature     = temperature,
            holiday_name    = holiday_name,
        )

        return {
            'date':           date,
            'item':           item,
            'location':       location,
            'ml_prediction':  round(ml_pred, 1),
            'rule_factor':    result['factor'],
            'final_forecast': result['adjusted'],
            'rules_applied':  result['rules'],
        }


if __name__ == "__main__":
    forecaster = HybridForecaster(verbose=True)

    # Test on full test set
    df = pd.read_csv('../data/processed/features.csv', parse_dates=['date'])
    test_df = df[df['date'] >= '2024-10-01'].copy()

    results, forecast_df = forecaster.evaluate(test_df)

    # Save forecast
    os.makedirs('../outputs/forecasts', exist_ok=True)
    forecast_df[['date','restaurant_id','item','quantity_sold',
                 'ml_prediction','rule_factor','final_forecast']]\
        .to_csv('../outputs/forecasts/hybrid_forecast.csv', index=False)
    print("\n✅ Saved → outputs/forecasts/hybrid_forecast.csv")

    # Single prediction demo
    print("\n--- Single Prediction Demo ---")
    pred = forecaster.predict_single(
        date         = "2025-04-13",
        item         = "Kottu",
        location     = "Colombo",
        holiday_name = "Sinhala & Tamil New Year",
        temperature  = 31,
        rainfall_mm  = 0,
        lag_7        = 65,
    )
    print(f"  Date         : {pred['date']}")
    print(f"  Item         : {pred['item']}")
    print(f"  ML Prediction: {pred['ml_prediction']}")
    print(f"  Rule Factor  : {pred['rule_factor']}")
    print(f"  Final Forecast: {pred['final_forecast']}")
    if pred['rules_applied']:
        print(f"  Rules Applied:")
        for r in pred['rules_applied']:
            print(f"    → {r['rule']}  ×{r['factor']}")
