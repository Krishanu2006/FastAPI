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
    interval: str = Query("1min", description="Interval: 1sec, 30sec, 1min")
):
    # Parse from_time
    try:
        from_dt = datetime.strptime(from_time, "%H:%M:%S")
    except:
        raise HTTPException(status_code=400, detail="Invalid from_time format")

    interval_map = {
        "1sec": timedelta(seconds=1),
        "30sec": timedelta(seconds=30),
        "1min": timedelta(minutes=1)
    }

    if interval not in interval_map:
        raise HTTPException(status_code=400, detail="Invalid interval. Use 1sec, 30sec, or 1min")

    interval_delta = interval_map[interval]
    to_dt = from_dt + interval_delta

    # Fetch document for given date
    doc = collection.find_one({"date": date}, {"_id": 0, "seconds_data": 1})
    if not doc:
        raise HTTPException(status_code=404, detail="Date not found")

    data = doc["seconds_data"]

    # Filter + group
    filtered = []
    for point in data:
        try:
            pt_time = datetime.strptime(point["time"], "%H:%M:%S")
            if from_dt <= pt_time < to_dt:
                filtered.append(point)
        except:
            continue

    if not filtered:
        return []

    avg_nifty = sum(p["NIFTY"] for p in filtered) / len(filtered)
    return [{
        "time": from_dt.strftime("%H:%M:%S"),
        "NIFTY": round(avg_nifty, 2)
    }]

