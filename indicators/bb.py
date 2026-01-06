from fastapi import APIRouter, Query, HTTPException
import numpy as np
from db import collection
from collections import defaultdict
from datetime import datetime

router = APIRouter()

interval_map = {
    "1sec": 1,
    "30sec": 30,
    "1min": 60,
    "5min": 300
}
def floor_time(t: str, interval: str):
    dt = datetime.strptime(t, "%H:%M:%S")
    if interval == "1sec":
        return dt.replace(microsecond=0)
    if interval == "30sec":
        sec = (dt.second // 30) * 30
        return dt.replace(second=sec, microsecond=0)
    if interval == "1min":
        return dt.replace(second=0, microsecond=0)
    if interval == "5min":
        min5 = (dt.minute // 5) * 5
        return dt.replace(minute=min5, second=0, microsecond=0)
    return dt
def build_candles(data, interval):
    buckets = defaultdict(list)
    for row in data:
        bucket_time = floor_time(row["time"], interval)
        buckets[bucket_time].append(row)

    times = []
    closes = []

    for t in sorted(buckets):
        last = buckets[t][-1]
        try:
            closes.append(float(last["NIFTY"]))
            times.append(t.strftime("%H:%M:%S"))
        except (TypeError, ValueError, KeyError):
            continue

    return times, np.array(closes)
@router.get("/nifty-bb")
def get_bb(date: str = Query(...), interval: str = Query(...), window: int = Query(20), multiplier: float = Query(2.0)):
    step = interval_map.get(interval)
    if step is None:
        raise HTTPException(status_code=400, detail="Invalid interval")

    doc = collection.find_one({"date": date})
    if not doc or "seconds_data" not in doc:
        raise HTTPException(status_code=404, detail="Date not found or no seconds_data")

    data = sorted(doc["seconds_data"], key=lambda x: x["time"])
    times, closes = build_candles(data, interval)

    if len(closes) < window:
        raise HTTPException(status_code=400, detail="Not enough data for BB")

    result = []
    for i in range(window - 1, len(closes)):
        slice_ = closes[i - window + 1:i + 1]
        mean = slice_.mean()
        std = slice_.std(ddof=0)
        result.append({
            "time": times[i],
            "sma": round(mean, 2),
            "upper": round(mean + multiplier * std, 2),
            "lower": round(mean - multiplier * std, 2)
        })

    return result