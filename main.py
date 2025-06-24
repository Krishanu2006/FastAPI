from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Literal
from pymongo import MongoClient
from datetime import datetime, timedelta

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

class NiftyPoint(BaseModel):
    time: str
    NIFTY: float

class NiftyRequest(BaseModel):
    date: str
    from_time: str
    to_time: str
    interval: Literal["1sec", "30sec", "1min"]

def parse_time_str(t: str) -> datetime:
    return datetime.strptime(t, "%H:%M:%S")

def format_time(t: datetime) -> str:
    return t.strftime("%H:%M:%S")

@app.post("/nifty-range", response_model=List[NiftyPoint])
def get_nifty_range(req: NiftyRequest):
    # Validate inputs
    try:
        from_time = parse_time_str(req.from_time)
        to_time = parse_time_str(req.to_time)
        assert from_time <= to_time
    except Exception as e:
        raise HTTPException(status_code=400, detail="Invalid time range")

    interval_map = {
        "1sec": timedelta(seconds=1),
        "30sec": timedelta(seconds=30),
        "1min": timedelta(minutes=1)
    }

    interval_delta = interval_map.get(req.interval)
    if not interval_delta:
        raise HTTPException(status_code=400, detail="Unsupported interval")

    # Fetch document for the given date
    doc = collection.find_one({"date": req.date}, {"_id": 0, "seconds_data": 1})
    if not doc:
        raise HTTPException(status_code=404, detail="Date not found")

    data = doc["seconds_data"]

    # Filter points in the time range
    filtered = [point for point in data if req.from_time <= point["time"] <= req.to_time]

    # Group by interval
    result = []
    current_time = from_time

    while current_time <= to_time:
        next_time = current_time + interval_delta
        # Format to compare with time strings
        group = [
            point for point in filtered
            if current_time.strftime("%H:%M:%S") <= point["time"] < next_time.strftime("%H:%M:%S")
        ]
        if group:
            # Simple average or pick first – change as needed
            avg_nifty = sum(p["NIFTY"] for p in group) / len(group)
            result.append({
                "time": current_time.strftime("%H:%M:%S"),
                "NIFTY": round(avg_nifty, 2)
            })
        current_time = next_time

    return result
