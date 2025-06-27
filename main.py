# fastapi_app.py
from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Dict
from datetime import datetime, timedelta
from pymongo import MongoClient
from pydantic import BaseModel, Field

# ─────────────────────────  FastAPI boilerplate  ────────────────────────── #
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

client = MongoClient("mongodb://localhost:27017")
db = client["Nifty"]
collection = db["NIFTY"]
# ─────────────────────────────────────────────────────────────────────────── #

# ─────────── Existing single-interval endpoint (unchanged) ──────────────── #
class NiftyPoint(BaseModel):
    time: str
    NIFTY: float

@app.get("/nifty-range", response_model=List[NiftyPoint])
def get_nifty_data(
    date: str = Query(..., regex=r"\d{4}-\d{2}-\d{2}"),
    from_time: str = Query(..., regex=r"\d{2}:\d{2}:\d{2}"),
    interval: str = Query("1min", enum=["1sec", "30sec", "1min"])
):
    try:
        from_dt = datetime.strptime(from_time, "%H:%M:%S")
    except ValueError:
        raise HTTPException(400, "Invalid from_time format")

    span = {"1sec": 1, "30sec": 30, "1min": 60}[interval]
    to_dt = from_dt + timedelta(seconds=span)

    doc = collection.find_one({"date": date}, {"_id": 0, "seconds_data": 1})
    if not doc:
        raise HTTPException(404, "Date not found")

    points = [
        p for p in doc["seconds_data"]
        if from_dt <= datetime.strptime(p["time"], "%H:%M:%S") < to_dt
    ]
    if not points:
        return []

    avg = sum(p["NIFTY"] for p in points) / len(points)
    return [{"time": from_dt.strftime("%H:%M:%S"), "NIFTY": round(avg, 2)}]
# ─────────────────────────────────────────────────────────────────────────── #

# ─────────── New bulk endpoint for 1 s / 30 s / 1 m / 5 m ──────────────── #
class IntervalResponse(BaseModel):
    time: str
    NIFTY: float

class BulkResponse(BaseModel):
    sec1:  List[IntervalResponse] = Field(..., alias="1sec")
    sec30: List[IntervalResponse] = Field(..., alias="30sec")
    min1:  List[IntervalResponse] = Field(..., alias="1min")
    min5:  List[IntervalResponse] = Field(..., alias="5min")

def _bucket_start(ts: datetime, size: int) -> datetime:
    """Rounds `ts` down to nearest `size`-second bucket."""
    seconds = ts.hour*3600 + ts.minute*60 + ts.second
    snapped = seconds - (seconds % size)
    return datetime(1900, 1, 1) + timedelta(seconds=snapped)

def _aggregate(seconds_data: List[Dict], bucket_sec: int) -> List[Dict]:
    """Groups points into `bucket_sec`-second buckets and averages NIFTY."""
    buckets: Dict[str, List[float]] = {}
    for p in seconds_data:
        ts = datetime.strptime(p["time"], "%H:%M:%S")
        key = _bucket_start(ts, bucket_sec).strftime("%H:%M:%S")
        buckets.setdefault(key, []).append(p["NIFTY"])

    return [
        {"time": t, "NIFTY": round(sum(vals) / len(vals), 2)}
        for t, vals in sorted(buckets.items())
    ]

@app.get("/nifty-intervals", response_model=BulkResponse, response_model_by_alias=True)
def get_all_intervals(
    date: str = Query(..., regex=r"\d{4}-\d{2}-\d{2}")
):
    doc = collection.find_one({"date": date}, {"_id": 0, "seconds_data": 1})
    if not doc:
        raise HTTPException(404, "Date not found")

    raw = sorted(doc["seconds_data"], key=lambda p: p["time"])   # 1-sec data

    resp = {
        "1sec":  [{"time": p["time"], "NIFTY": p["NIFTY"]} for p in raw],
        "30sec": _aggregate(raw,  30),
        "1min":  _aggregate(raw,  60),
        "5min":  _aggregate(raw, 300)
    }
    return resp
# ─────────────────────────────────────────────────────────────────────────── #
