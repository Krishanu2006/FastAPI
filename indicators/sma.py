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

@router.get("/nifty-sma")
def get_sma(date: str = Query(...), interval: str = Query(...), window: int = Query(14)):
    step = interval_map.get(interval)
    if step is None:
        raise HTTPException(status_code=400, detail="Invalid interval")

    doc = collection.find_one({"date": date})
    if not doc:
        raise HTTPException(status_code=404, detail="Date not found")
    
    data = sorted(doc["seconds_data"], key = lambda x: x["time"])

    prices = []
    times = []

    for i in range (0,len(data),step):
        chunk = data[i:i+step]
        if len(chunk)<step:
            continue
        try:
            closing_price = float(chunk[-1]["NIFTY"])
            closing_time = chunk[-1]["time"]
        except(TypeError,ValueError,KeyError):
            continue
        prices.append(closing_price)
        times.append(closing_time)

    if len(prices) < window:
        raise HTTPException(status_code=400, detail="Not enough data for SMA")

    # sma = np.convolve(prices, np.ones(window)/window, mode='valid')
    # result = [{"time": times[i+window-1], "value": float(s)} for i, s in enumerate(sma)]
    
    # print("Returning", len(result), "SMA points")
    sma = []
    for i in range(len(prices)-window+1):
        avg = sum(prices[i:i+window])/window
        sma.append(avg)
    result = [
        {
            "time":times[i+window-1],
            "value":float(sma[i])
        }
        for i in range(len(sma))
    ]
    return result