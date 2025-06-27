# fastapi_app.py
from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Dict
from datetime import datetime, timedelta
from pymongo import MongoClient
from pydantic import BaseModel, Field

# ─────────────────────────── FastAPI setup ─────────────────────────── #
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # adjust as needed
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

client = MongoClient("mongodb://localhost:27017")
db = client["Nifty"]
collection = db["NIFTY"]
# ────────────────────────────────────────────────────────────────────── #

# ───────────────────────────── Models ──────────────────────────────── #
class NiftyPoint(BaseModel):
    time: str            # bucket start time (HH:MM:SS)
    NIFTY: float         # averaged value for the bucket

class IntervalResponse(BaseModel):
    time: str
    NIFTY: float

class BulkResponse(BaseModel):
    sec1:  List[IntervalResponse] = Field(..., alias="1sec")
    sec30: List[IntervalResponse] = Field(..., alias="30sec")
    min1:  List[IntervalResponse] = Field(..., alias="1min")
    min5:  List[IntervalResponse] = Field(..., alias="5min")
# ────────────────────────────────────────────────────────────────────── #

# ─────────────── /nifty-range : any custom time window ─────────────── #
@app.get("/nifty-range", response_model=List[NiftyPoint])
def get_nifty_data(
    date: str = Query(..., regex=r"\d{4}-\d{2}-\d{2}"),
    from_time: str = Query(..., regex=r"\d{2}:\d{2}:\d{2}"),
    to_time: str   = Query(..., regex=r"\d{2}:\d{2}:\d{2}"),
    interval: str  = Query("1min", enum=["1sec", "30sec", "1min", "5min"])
):
    """Return averaged NIFTY buckets between from_time and to_time."""
    try:
        from_dt = datetime.strptime(from_time, "%H:%M:%S")
        to_dt   = datetime.strptime(to_time,   "%H:%M:%S")
    except ValueError:
        raise HTTPException(400, "Time must be HH:MM:SS")

    if to_dt <= from_dt:
        raise HTTPException(400, "`to_time` must be after `from_time`")

    span = {"1sec": 1, "30sec": 30, "1min": 60, "5min": 300}[interval]

    doc = collection.find_one({"date": date}, {"_id": 0, "seconds_data": 1})
    if not doc or "seconds_data" not in doc:
        raise HTTPException(404, "Date not found")

    # Filter raw 1-second points inside the window once
    window_pts = [
        p for p in doc["seconds_data"]
        if from_dt <= datetime.strptime(p["time"], "%H:%M:%S") < to_dt
    ]

    # Walk bucket-by-bucket and average points that fall inside each span
    result: List[Dict] = []
    t = from_dt
    while t < to_dt:
        bucket_end = t + timedelta(seconds=span)
        vals = [
            p["NIFTY"] for p in window_pts
            if t <= datetime.strptime(p["time"], "%H:%M:%S") < bucket_end
        ]
        if vals:  # skip empty buckets
            result.append({
                "time":  t.strftime("%H:%M:%S"),
                "NIFTY": round(sum(vals) / len(vals), 2)
            })
        t = bucket_end

    return result
# ────────────────────────────────────────────────────────────────────── #

# ─────────────── /nifty-intervals : whole-day aggregates ───────────── #
def _bucket_start(ts: datetime, size: int) -> datetime:
    secs = ts.hour * 3600 + ts.minute * 60 + ts.second
    snapped = secs - (secs % size)
    return datetime(1900, 1, 1) + timedelta(seconds=snapped)

def _aggregate(seconds_data: List[Dict], bucket_sec: int) -> List[Dict]:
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
    """Return 1-sec, 30-sec, 1-min, and 5-min series for the whole session."""
    doc = collection.find_one({"date": date}, {"_id": 0, "seconds_data": 1})
    if not doc or "seconds_data" not in doc:
        raise HTTPException(404, "Date not found")

    raw = sorted(doc["seconds_data"], key=lambda p: p["time"])  # 1-sec data sorted

    return {
        "1sec":  [{"time": p["time"], "NIFTY": p["NIFTY"]} for p in raw],
        "30sec": _aggregate(raw, 30),
        "1min":  _aggregate(raw, 60),
        "5min":  _aggregate(raw, 300),
    }
# ────────────────────────────────────────────────────────────────────── #
