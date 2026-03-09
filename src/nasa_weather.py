"""
nasa_weather.py
Fetches real weather data from NASA POWER API (free, no API key required).
Documentation: https://power.larc.nasa.gov/docs/services/api/

Note: NASA POWER uses -999 as a fill value for missing/unprocessed data.
      Data typically has a 7-10 day processing lag. All -999 values are
      filtered and treated as unavailable, falling back to CSV/climatology.
"""

import requests
from datetime import datetime, timedelta
from functools import lru_cache
from typing import Optional

# Sri Lankan city coordinates
LOCATION_COORDS = {
    "Colombo":     {"lat":  6.9271, "lon": 79.8612},
    "Kandy":       {"lat":  7.2906, "lon": 80.6337},
    "Galle":       {"lat":  6.0535, "lon": 80.2210},
    "Negombo":     {"lat":  7.2084, "lon": 79.8358},
    "Jaffna":      {"lat":  9.6615, "lon": 80.0255},
    "Matara":      {"lat":  5.9549, "lon": 80.5550},
    "Trincomalee": {"lat":  8.5874, "lon": 81.2152},
}

NASA_POWER_URL = "https://power.larc.nasa.gov/api/temporal/daily/point"
PARAMETERS     = "T2M,PRECTOTCORR,RH2M"
TIMEOUT_SEC    = 10
NASA_LAG_DAYS  = 10   # NASA POWER data is typically 7-10 days behind today


def _is_fill(value: float) -> bool:
    """Return True if the value is a NASA fill/missing marker (-999)."""
    return value < -900


def _condition(temp: float, rain_mm: float) -> str:
    """Derive a human-readable condition string."""
    if rain_mm >= 20:
        return "Heavy Rain"
    if rain_mm >= 5:
        return "Rainy"
    if rain_mm > 0:
        return "Light Rain"
    if temp >= 33:
        return "Hot & Sunny"
    return "Sunny" if temp >= 27 else "Cloudy"


@lru_cache(maxsize=512)
def fetch_nasa_weather(date_str: str, location: str) -> Optional[dict]:
    """
    Fetch daily weather from NASA POWER for a single date + Sri Lankan city.
    Returns None if date is too recent (within NASA_LAG_DAYS) or data is missing.
    Results are in-memory cached.
    """
    coords = LOCATION_COORDS.get(location)
    if not coords:
        return None

    d = datetime.strptime(date_str, "%Y-%m-%d")
    today = datetime.utcnow().date()

    # NASA has a processing lag — avoid calling for recent dates to prevent -999
    if d.date() > today - timedelta(days=NASA_LAG_DAYS):
        return None

    date_fmt = d.strftime("%Y%m%d")
    params = {
        "parameters": PARAMETERS,
        "community":  "RE",
        "longitude":  coords["lon"],
        "latitude":   coords["lat"],
        "start":      date_fmt,
        "end":        date_fmt,
        "format":     "JSON",
    }

    try:
        resp = requests.get(NASA_POWER_URL, params=params, timeout=TIMEOUT_SEC)
        resp.raise_for_status()
        props = resp.json()["properties"]["parameter"]

        temp_raw     = float(props["T2M"][date_fmt])
        rain_raw     = float(props["PRECTOTCORR"][date_fmt])
        humidity_raw = float(props["RH2M"][date_fmt])

        # Reject -999 fill values — fall back to CSV/climatology instead
        if _is_fill(temp_raw) or _is_fill(humidity_raw):
            return None

        temp     = round(temp_raw, 1)
        rain_mm  = round(max(rain_raw, 0.0), 1) if not _is_fill(rain_raw) else 0.0
        humidity = round(humidity_raw, 1)

        return {
            "temperature":  temp,
            "rainfall_mm":  rain_mm,
            "humidity_pct": humidity,
            "condition":    _condition(temp, rain_mm),
            "source":       "nasa_power",
        }
    except Exception:
        return None


def fetch_nasa_weather_range(date_from: str, date_to: str, location: str) -> list:
    """
    Fetch a date-range of weather from NASA POWER.
    Automatically clips end date to NASA_LAG_DAYS before today.
    Skips any records with -999 fill values.
    """
    coords = LOCATION_COORDS.get(location)
    if not coords:
        return []

    today    = datetime.utcnow().date()
    max_date = today - timedelta(days=NASA_LAG_DAYS)
    end_date = datetime.strptime(date_to, "%Y-%m-%d").date()

    if end_date > max_date:
        end_date = max_date
    if datetime.strptime(date_from, "%Y-%m-%d").date() > max_date:
        return []

    params = {
        "parameters": PARAMETERS,
        "community":  "RE",
        "longitude":  coords["lon"],
        "latitude":   coords["lat"],
        "start":      date_from.replace("-", ""),
        "end":        end_date.strftime("%Y%m%d"),
        "format":     "JSON",
    }

    try:
        resp = requests.get(NASA_POWER_URL, params=params, timeout=20)
        resp.raise_for_status()
        props = resp.json()["properties"]["parameter"]

        records = []
        for date_key in sorted(props["T2M"].keys()):
            temp_raw     = float(props["T2M"][date_key])
            rain_raw     = float(props["PRECTOTCORR"][date_key])
            humidity_raw = float(props["RH2M"][date_key])

            if _is_fill(temp_raw) or _is_fill(humidity_raw):
                continue

            temp    = round(temp_raw, 1)
            rain_mm = round(max(rain_raw, 0.0), 1) if not _is_fill(rain_raw) else 0.0
            records.append({
                "date":         "{}-{}-{}".format(date_key[:4], date_key[4:6], date_key[6:]),
                "location":     location,
                "temperature":  temp,
                "rainfall_mm":  rain_mm,
                "humidity_pct": round(humidity_raw, 1),
                "condition":    _condition(temp, rain_mm),
                "source":       "nasa_power",
            })
        return records
    except Exception:
        return []
