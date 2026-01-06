from fastapi import APIRouter, Query, HTTPException
import numpy as np
import pandas as pd
from db import collection

router = APIRouter()

interval_map = {"1sec": 1, "30sec": 30, "1min": 60, "5min": 300}

@router.get("/nifty-rsi")
def get_rsi(
    date: str = Query(...),
    interval: str = Query(...),
    span: int = Query(14)
):
    seconds = interval_map.get(interval)
    if not seconds:
        raise HTTPException(status_code=400, detail="Invalid interval")

    doc = collection.find_one({"date": date})
    if not doc or "seconds_data" not in doc:
        raise HTTPException(status_code=404, detail="Invalid date or no data found")

    raw = doc["seconds_data"]
    data = raw[::seconds]

    times = [item["time"] for item in data]
    prices = pd.Series([item["NIFTY"] for item in data])

    if len(prices) <= span:
        raise HTTPException(
            status_code=400,
            detail="Not enough data to calculate RSI"
        )

    delta = prices.diff()
    gain = delta.where(delta > 0, 0.0)
    loss = -delta.where(delta < 0, 0.0)

    avg_gain = [None] * len(gain)
    avg_loss = [None] * len(loss)

    avg_gain[span] = gain.iloc[1:span+1].mean()
    avg_loss[span] = loss.iloc[1:span+1].mean()

    for i in range(span + 1, len(gain)):
        avg_gain[i] = (avg_gain[i - 1] * (span - 1) + gain.iloc[i]) / span
        avg_loss[i] = (avg_loss[i - 1] * (span - 1) + loss.iloc[i]) / span

    rsi_data = []
    for i in range(span, len(prices)):
        if avg_loss[i] == 0:
            rsi = 100
        else:
            rs = avg_gain[i] / avg_loss[i]
            rsi = 100 - (100 / (1 + rs))

        rsi_data.append({
            "time": times[i],
            "RSI": round(rsi, 2)
        })

    return rsi_data
