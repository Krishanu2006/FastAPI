from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import numpy as np
from db import collection
from pymongo import MongoClient
from indicators import sma

app = FastAPI()

# Enable CORS for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Connect to MongoDB
client = MongoClient("mongodb://localhost:27017")
db = client["Nifty"]
collection = db["NIFTY"]

# Mapping from string to seconds
interval_map = {
    "1sec": 1,
    "30sec": 30,
    "1min": 60,
    "5min": 300
}

@app.get("/nifty-range")
def get_nifty_range(
    date: str = Query(...),
    interval: str = Query(...)
):
    seconds = interval_map.get(interval)
    if seconds is None:
        raise HTTPException(status_code=400, detail="Invalid interval")

    doc = collection.find_one({"date": date})
    if not doc:
        raise HTTPException(status_code=404, detail="Date not found")

    result = [
        {"time": item["time"], "NIFTY": item["NIFTY"]}
        for item in doc["seconds_data"][::seconds]
    ]
    return result

@app.get("/nifty-candles")
def get_nifty_candles(
    date: str = Query(...),
    interval: str = Query(...)
):
    seconds = interval_map.get(interval)
    if seconds is None:
        raise HTTPException(status_code=400, detail="Invalid interval")

    doc = collection.find_one({"date": date})
    if not doc:
        raise HTTPException(status_code=404, detail="Date not found")

    data2 = [
        [item['time'], item['NIFTY']]
        for item in doc['seconds_data']
    ]

    trimmed_length = len(data2) - (len(data2) % seconds)
    data_trimmed = data2[:trimmed_length]

    time_array = [item[0] for item in data_trimmed]
    nifty_array = np.array([item[1] for item in data_trimmed])

    reshaped = nifty_array.reshape(-1, seconds)
    reshaped_time = np.array(time_array).reshape(-1, seconds)

    open_time = reshaped_time[:, 0].tolist()
    opens = reshaped[:, 0]
    highs = reshaped.max(axis=1)
    lows = reshaped.min(axis=1)
    closes = reshaped[:, -1]

    ohlc = [
        {
            "time": open_time[i],
            "open": float(opens[i]),
            "high": float(highs[i]),
            "low": float(lows[i]),
            "close": float(closes[i])
        }
        for i in range(len(open_time))
    ]
    return ohlc
app.include_router(sma.router)