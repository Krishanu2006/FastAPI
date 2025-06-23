from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pymongo import MongoClient
from datetime import datetime
from collections import defaultdict
import statistics
import os

app = FastAPI()

# Allow React frontend access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # Change "*" to your frontend URL in production
    allow_methods=["*"],
    allow_headers=["*"],
)

# MongoDB connection
client = MongoClient("mongodb://localhost:27017")
db = client["Nifty"]
collection = db["NIFTY"]

@app.get("/api/nifty")
def get_nifty_by_date(date: str):
    """Fetch second-wise NIFTY data for a specific date (YYYY-MM-DD)"""
    try:
        result = collection.find_one({"date": date})
        if not result:
            raise HTTPException(status_code=404, detail="No data found for that date.")
        return result["seconds_data"]
        seconds_data = result.get("seconds_data", [])
        if not seconds_data:
            return []

            # Group prices by minute
        minute_grouped = defaultdict(list)

        for entry in seconds_data:
            time_str = entry.get("time")  # Example: "09:15:24"
            price = entry.get("price")
            if time_str and price is not None:
                minute = time_str[:5]  # "HH:MM"
                minute_grouped[minute].append(price)

        # Aggregate: average price for each minute
        minute_data = []
        for minute, prices in sorted(minute_grouped.items()):
            avg_price = round(statistics.mean(prices), 2)
            minute_data.append({
                "time": minute,
                "price": avg_price
            })

        return minute_data

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
