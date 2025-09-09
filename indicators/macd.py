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

def calculate_ema(prices, span):
    ema = []
    k = 2 / (span + 1)
    for i, price in enumerate(prices):
        if i == 0:
            ema.append(price)  # first EMA = first price
        else:
            ema.append(price * k + ema[-1] * (1 - k))
    return np.array(ema)

@router.get("/nifty-macd")
def get_macd(
    date: str = Query(...),
    interval: str = Query(...),
    short: int = Query(12),
    long: int = Query(26),
    signal: int = Query(9)
):
    seconds = interval_map.get(interval)
    if seconds is None:
        raise HTTPException(status_code=400, detail="Invalid interval")

    # Fetch document
    doc = collection.find_one({"date": date})
    if not doc:
        raise HTTPException(status_code=404, detail="Date not found")

    prices = [item['NIFTY'] for item in doc['seconds_data'][::seconds]]
    times = [item['time'] for item in doc['seconds_data'][::seconds]]

    if len(prices) < long + signal:
        raise HTTPException(status_code=400, detail="Not enough data for MACD")

    # Step 1: Calculate EMAs
    ema_short = calculate_ema(prices, short)
    ema_long = calculate_ema(prices, long)

    # Step 2: MACD Line
    macd_line = ema_short - ema_long

    # Step 3: Signal Line (EMA of MACD)
    signal_line = calculate_ema(macd_line.tolist(), signal)

    # Step 4: Histogram
    histogram = macd_line - signal_line

    # Prepare results
    result = [
        {
            "time": times[i],
            "macd": float(macd_line[i]),
            "signal": float(signal_line[i]),
            "histogram": float(histogram[i])
        }
        for i in range(len(prices))
    ]

    print("Returning", len(result), "MACD points")
    return result
