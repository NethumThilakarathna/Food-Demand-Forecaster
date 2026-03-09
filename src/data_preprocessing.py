"""
data_preprocessing.py
Loads and cleans raw data for the forecasting pipeline.
"""

import pandas as pd
import numpy as np
import os


def load_sales(path="../data/raw/sales_data.csv"):
    df = pd.read_csv(path, parse_dates=['date'])
    df = df[df['quantity_sold'] >= 0]
    df = df[df['revenue_lkr'] >= 0]
    df = df.sort_values(['restaurant_id', 'item', 'date']).reset_index(drop=True)
    print(f"✅ Sales loaded       : {df.shape}")
    return df


def load_weather(path="../data/external/weather_data.csv"):
    df = pd.read_csv(path, parse_dates=['date'])
    df['rainfall_mm'] = df['rainfall_mm'].fillna(0)
    df['temperature'] = df['temperature'].fillna(df['temperature'].mean())
    df['humidity_pct'] = df['humidity_pct'].fillna(df['humidity_pct'].mean())
    print(f"✅ Weather loaded     : {df.shape}")
    return df


def load_calendar(path="../data/external/sl_cultural_calendar.csv"):
    df = pd.read_csv(path, parse_dates=['date'])
    print(f"✅ Calendar loaded    : {df.shape}")
    return df


def load_invoices(path="../data/raw/supplier_invoices.csv"):
    df = pd.read_csv(path, parse_dates=['date'])
    print(f"✅ Invoices loaded    : {df.shape}")
    return df


def merge_all(sales, weather, calendar):
    # Merge weather
    df = sales.merge(
        weather[['date','location','temperature','humidity_pct','rainfall_mm']],
        on=['date','location'], how='left'
    )
    # Merge calendar
    df = df.merge(
        calendar[['date','event_name','multiplier','impact_level']],
        on='date', how='left'
    )
    df['event_name']   = df['event_name'].fillna('None')
    df['multiplier']   = df['multiplier'].fillna(1.0)
    df['impact_level'] = df['impact_level'].fillna('Normal')
    df['rainfall_mm']  = df['rainfall_mm'].fillna(0)
    df['temperature']  = df['temperature'].fillna(30)
    df['humidity_pct'] = df['humidity_pct'].fillna(75)
    print(f"✅ Merged dataset     : {df.shape}")
    return df


def run_pipeline(save=True):
    sales    = load_sales()
    weather  = load_weather()
    calendar = load_calendar()
    df       = merge_all(sales, weather, calendar)
    if save:
        os.makedirs('../data/processed', exist_ok=True)
        df.to_csv('../data/processed/merged.csv', index=False)
        print("✅ Saved → data/processed/merged.csv")
    return df


if __name__ == "__main__":
    run_pipeline()
