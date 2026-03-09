"""
feature_engineering.py
Engineers all features needed for the ML model from merged data.
"""

import pandas as pd
import numpy as np
import json
import os
from sklearn.preprocessing import LabelEncoder


FEATURES = [
    'day_of_week', 'month', 'year', 'quarter', 'week_of_year',
    'day_of_month', 'is_weekend', 'is_month_start', 'is_month_end',
    'is_holiday', 'multiplier', 'impact_enc',
    'is_pre_holiday', 'is_post_holiday',
    'temperature', 'humidity_pct', 'rainfall_mm',
    'is_rainy', 'is_hot', 'is_humid',
    'lag_1', 'lag_7', 'lag_14', 'lag_30',
    'rolling_7d_avg', 'rolling_14d_avg', 'rolling_30d_avg',
    'restaurant_enc', 'item_enc', 'season_enc',
]

TARGET = 'quantity_sold'


def add_time_features(df):
    df['year']           = df['date'].dt.year
    df['quarter']        = df['date'].dt.quarter
    df['week_of_year']   = df['date'].dt.isocalendar().week.astype(int)
    df['day_of_month']   = df['date'].dt.day
    df['is_month_start'] = df['date'].dt.is_month_start.astype(int)
    df['is_month_end']   = df['date'].dt.is_month_end.astype(int)
    return df


def add_season(df):
    def get_season(m):
        if m in [3,4,5]:   return 'Hot'
        elif m in [6,7,8]: return 'Monsoon'
        elif m in [9,10]:  return 'Post-Monsoon'
        else:              return 'Cool'
    df['season'] = df['month'].apply(get_season)
    return df


def add_weather_features(df):
    df['is_rainy'] = (df['rainfall_mm'] > 5).astype(int)
    df['is_hot']   = (df['temperature'] > 31).astype(int)
    df['is_humid'] = (df['humidity_pct'] > 80).astype(int)
    return df


def add_holiday_window(df, calendar_dates):
    df['is_pre_holiday']  = df['date'].apply(
        lambda d: int(str((d + pd.Timedelta(days=1)).date()) in calendar_dates))
    df['is_post_holiday'] = df['date'].apply(
        lambda d: int(str((d - pd.Timedelta(days=1)).date()) in calendar_dates))
    return df


def add_lag_features(df):
    df = df.sort_values(['restaurant_id','item','date'])
    for lag in [1, 7, 14, 30]:
        df[f'lag_{lag}'] = df.groupby(['restaurant_id','item'])['quantity_sold'].shift(lag)
    return df


def add_rolling_features(df):
    for window in [7, 14, 30]:
        df[f'rolling_{window}d_avg'] = (
            df.groupby(['restaurant_id','item'])['quantity_sold']
            .transform(lambda x: x.shift(1).rolling(window, min_periods=1).mean())
        )
    return df


def encode_categoricals(df):
    le_rest   = LabelEncoder()
    le_item   = LabelEncoder()
    le_season = LabelEncoder()
    le_impact = LabelEncoder()

    df['restaurant_enc'] = le_rest.fit_transform(df['restaurant_id'])
    df['item_enc']       = le_item.fit_transform(df['item'])
    df['season_enc']     = le_season.fit_transform(df['season'])
    df['impact_enc']     = le_impact.fit_transform(df['impact_level'])
    return df


def run_feature_engineering(df, calendar_df, save=True, drop_na=True):
    print("🔧 Engineering features...")
    calendar_dates = set(calendar_df['date'].dt.strftime('%Y-%m-%d'))

    df = add_time_features(df)
    df = add_season(df)
    df = add_weather_features(df)
    df = add_holiday_window(df, calendar_dates)
    df = add_lag_features(df)
    df = add_rolling_features(df)
    df = encode_categoricals(df)

    if drop_na:
        before = len(df)
        df = df.dropna(subset=['lag_1','lag_7','lag_14','lag_30'])
        print(f"   Dropped {before-len(df):,} NaN rows (lag warmup)")

    print(f"✅ Features ready     : {df.shape}  |  {len(FEATURES)} features")

    if save:
        os.makedirs('../data/processed', exist_ok=True)
        df.to_csv('../data/processed/features.csv', index=False)
        with open('../data/processed/feature_list.json', 'w') as f:
            json.dump({'features': FEATURES, 'target': TARGET}, f, indent=2)
        print("✅ Saved → data/processed/features.csv")

    return df


if __name__ == "__main__":
    import sys
    sys.path.append('..')
    from src.data_preprocessing import run_pipeline
    import pandas as pd

    df       = run_pipeline(save=False)
    calendar = pd.read_csv('../data/external/sl_cultural_calendar.csv', parse_dates=['date'])
    run_feature_engineering(df, calendar)
