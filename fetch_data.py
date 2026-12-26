"""Download the data snapshot used by analysis.ipynb.

The city's API only serves about the last two years, so the snapshot is kept in data/.
Running this again gets whatever is available today for the same dates, which may be less.
"""
import io
import json
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlencode
from urllib.request import urlopen

import pandas as pd

FIRST, LAST = "2024-12-24", "2026-12-22"
CITY = "https://data.melbourne.vic.gov.au/api/explore/v2.1/catalog/datasets"
COUNTS = f"{CITY}/pedestrian-counting-system-monthly-counts-per-hour"
PLACE = {"latitude": -37.814, "longitude": 144.963, "start_date": FIRST, "end_date": LAST, "timezone": "Australia/Melbourne"}


def get(url, **params):
    with urlopen(f"{url}?{urlencode(params)}", timeout=100) as r:
        return r.read()


def month_of_counts(month):
    start, end = max(str(month.start_time.date()), FIRST), min(str(month.end_time.date()), LAST)
    where = f"sensing_date >= date'{start}' and sensing_date <= date'{end}'"
    part = pd.read_parquet(io.BytesIO(get(f"{COUNTS}/exports/parquet", select="location_id,sensing_date,hourday,pedestriancount", where=where)))
    expected = json.loads(get(f"{COUNTS}/records", where=where, limit=1))["total_count"]
    if len(part) != expected:
        raise RuntimeError(f"{month}: got {len(part)} rows, expected {expected}")
    return part


def hourly(url, variables):
    return pd.DataFrame(json.loads(get(url, hourly=",".join(variables), **PLACE))["hourly"])


if __name__ == "__main__":
    with ThreadPoolExecutor(6) as pool:
        counts = pd.concat(pool.map(month_of_counts, pd.period_range(FIRST, LAST, freq="M")))
    counts = counts.astype({"location_id": "int16", "hourday": "int8", "pedestriancount": "int32"})
    counts["sensing_date"] = pd.to_datetime(counts.sensing_date)
    counts.sort_values(["location_id", "sensing_date", "hourday"]).to_parquet("data/counts.parquet", index=False)

    sensors = pd.read_csv(io.BytesIO(get(f"{CITY}/pedestrian-counting-system-sensor-locations/exports/csv")), sep=";")
    sensors[["location_id", "sensor_description", "latitude", "longitude"]].drop_duplicates("location_id").to_csv("data/sensors.csv", index=False)

    # Forecasts as they stood 1, 2, 3 and 7 days earlier, plus the weather that actually happened
    names = [f"{v}_previous_day{d}" for d in (1, 2, 3, 7) for v in ("temperature_2m", "precipitation")]
    forecast = hourly("https://previous-runs-api.open-meteo.com/v1/forecast", names)
    actual = hourly("https://archive-api.open-meteo.com/v1/archive", ["temperature_2m", "precipitation"])
    forecast.merge(actual, on="time", validate="1:1").to_parquet("data/weather.parquet", index=False)
    print(f"{len(counts):,} counts, {len(sensors)} sensors, {len(forecast):,} hours of weather")
