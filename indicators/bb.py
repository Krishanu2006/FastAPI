from fastapi import APIRouter, Query, HTTPException
from pymongo import MongoClient
import pandas as pd
import numpy as np

router = APIRouter()

client = MongoClient("mongodb://localhost:27017")
db = client["Nifty"]
collection = db["NIFTY"]

# Interval map from string to seconds
interval_map = {
    "1sec": 1,
    "30sec": 30,
    "1min": 60,
    "5min": 300
}

@router.get("/nifty-bb")
def get_bollinger_bands(date: str = Query(...), interval: str = Query(...)):
    # Validate interval
    if interval not in interval_map:
        raise HTTPException(status_code=400, detail="Invalid interval")

    actual_interval = interval_map[interval]
    
    # Fetch document for the date
    doc = collection.find_one({"date": date})
    if not doc or 'seconds_data' not in doc:
        raise HTTPException(status_code=404, detail="Data not found for given date")
    
    # Prepare DataFrame
    data = pd.DataFrame(doc["seconds_data"])
    df = data[["time", "NIFTY"]].copy()
    df["NIFTY"] = pd.to_numeric(df["NIFTY"], errors="coerce")
    df.dropna(inplace=True)

    # Resample data into OHLC style if needed (optional)
    df = df.iloc[:len(df) - (len(df) % actual_interval)]
    df = df.groupby(df.index // actual_interval).agg({
        "time": "first",
        "NIFTY": "mean"
    }).reset_index(drop=True)

    df["MA"] = df["NIFTY"].rolling(window=20).mean()
    df["STD"] = df["NIFTY"].rolling(window=20).std()
    df["Upper"] = df["MA"] + (2 * df["STD"])
    df["Lower"] = df["MA"] - (2 * df["STD"])

    # Drop NaN rows (first 20 rows will be NaN)
    df.dropna(inplace=True)

    # Return Bollinger Band lines as list of {time, upper, lower, ma}
    result = [
        {
            "time": row["time"],
            "upper": row["Upper"],
            "lower": row["Lower"],
            "ma": row["MA"]
        }
        for _, row in df.iterrows()
    ]

    return result
