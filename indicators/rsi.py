from fastapi import APIRouter, Query, HTTPException
import numpy as np
import pandas as pd
from db import collection

router = APIRouter()

interval_map = {"1sec": 1, "30sec": 30, "1min": 60, "5min": 300}

@router.get("/nifty-rsi")
def get_rsi(date: str = Query(...), interval: str = Query(...), span: int = Query(14)):
    seconds = interval_map.get(interval)
    if not seconds:
        raise HTTPException(status_code=400, detail="Invalid interval")

    doc = collection.find_one({"date": date})
    if not doc or 'seconds_data' not in doc:
        raise HTTPException(status_code=404, detail="Invalid date or no seconds_data found.")

    try:
        raw = doc["seconds_data"]
        # downsample by interval
        data = raw[::seconds]

        times = [item['time'] for item in data]
        prices = pd.Series([item['NIFTY'] for item in data])

        delta = prices.diff()
        gain = delta.where(delta > 0, 0.0)
        loss = -delta.where(delta < 0, 0.0)

        avg_gain = gain.ewm(alpha=1/span, min_periods=span, adjust=False).mean()
        avg_loss = loss.ewm(alpha=1/span, min_periods=span, adjust=False).mean()

        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))

        rsi_data = [
            {"time": times[i], "RSI": round(rsi.iloc[i], 2)}
            for i in range(len(rsi)) if not pd.isna(rsi.iloc[i])
        ]

        return rsi_data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
