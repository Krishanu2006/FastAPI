from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import List
from pymongo import MongoClient
from datetime import datetime, timedelta
from pydantic import BaseModel

# Setup FastAPI app
app = FastAPI()

# CORS (for frontend like React)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Use ["http://localhost:3000"] for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# MongoDB client
client = MongoClient("mongodb://localhost:27017")
db = client["Nifty"]
collection = db["NIFTY"]

# Response model
class NiftyPoint(BaseModel):
    time: str
    NIFTY: float

# Helper functions
def parse_time_str(t: str) -> datetime:
    return datetime.strptime(t, "%H:%M:%S")

def format_time(dt: datetime) -> str:
    return dt.strftime("%H:%M:%S")

@app.get("/nifty-range", response_model=List[NiftyPoint])
def get_nifty_data(
    date: str = Query(..., description="Date in YYYY-MM-DD format"),
    from_time: str = Query(..., description="Start time in HH:MM:SS"),
    to_time: str = Query(..., description="End time in HH:MM:SS"),
    interval: str = Query("1sec", description="Interval: 1sec, 30sec, 1min")
):
    # Validate input
    try:
        from_dt = parse_time_str(from_time)
        to_dt = parse_time_str(to_time)
        assert from_dt <= to_dt
    except:
        raise HTTPException(status_code=400, detail="Invalid from_time/to_time")

    interval_map = {
        "1sec": timedelta(seconds=1),
        "30sec": timedelta(seconds=30),
        "1min": timedelta(minutes=1)
    }

    if interval not in interval_map:
        raise HTTPException(status_code=400, detail="Interval must be 1sec, 30sec, or 1min")

    interval_delta = interval_map[interval]

    # Fetch document for date
    doc = collection.find_one({"date": date}, {"_id": 0, "seconds_data": 1})
    if not doc:
        raise HTTPException(status_code=404, detail="Date not found in database")

    all_data = doc["seconds_data"]

    # Filter by time range
    filtered = []
    for point in all_data:
        try:
            point_time = parse_time_str(point["time"])
            if from_dt <= point_time <= to_dt:
                filtered.append({"time": point["time"], "NIFTY": point["NIFTY"]})
        except:
            continue

    # Group by interval
    grouped = []
    current = from_dt
    while current <= to_dt:
        next_time = current + interval_delta
        bucket = [
            p for p in filtered
            if current.strftime("%H:%M:%S") <= p["time"] < next_time.strftime("%H:%M:%S")
        ]
        if bucket:
            avg_nifty = sum(p["NIFTY"] for p in bucket) / len(bucket)
            grouped.append({
                "time": current.strftime("%H:%M:%S"),
                "NIFTY": round(avg_nifty, 2)
            })
        current = next_time

    return grouped
