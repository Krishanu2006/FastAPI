from fastapi import APIRouter, Query, HTTPException
import numpy as np
from db import collection

router = APIRouter()

interval_map = {
    "1sec": 1,
    "30sec": 30,
    "1min": 60,
    "5min": 300
}

def calculate_ema_numpy(prices, span):
    prices = np.asarray(prices)
    alpha = 2 / (span + 1)
    ema = np.zeros_like(prices, dtype=np.float64)
    ema[0] = prices[0]
    for i in range(1, len(prices)):
        ema[i] = alpha * prices[i] + (1 - alpha) * ema[i - 1]
    return ema

@router.get("/nifty-ema")
def get_ema(date: str = Query(...), interval: str = Query(...), span: int = Query(14)):
    step = interval_map.get(interval)
    if step is None:
        raise HTTPException(status_code=400, detail="Invalid interval")

    doc = collection.find_one({"date": date})
    if not doc or "seconds_data" not in doc:
        raise HTTPException(status_code=404, detail="Date not found")

    data = doc["seconds_data"]
    data = sorted(data,key=lambda x: x["time"])
    sampled = data[::step]
    prices = []
    times = []

    for item in sampled:
        try:
            price = float(item["NIFTY"])
        except(ValueError,KeyError,TypeError):
            continue
        prices.append(price)
        times.append(item["time"])

    if len(prices) < span:
        raise HTTPException(status_code=400, detail="Not enough data for SMA")

    ema = calculate_ema_numpy(prices,span)
    
    # print("Returning", len(ema), "SMA points")
    # return ema
    return [{"time": times[i], "EMA": float(ema[i])} for i in range(span-1,len(ema))]