from fastapi import APIRouter, Query, HTTPException
import numpy as np
import pandas as pd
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

@router.get("/nifty-rsi")
def get_rsi(date: str = Query(...), interval: str = Query(...), span: int = Query(14)):
    doc = collection.find_one({"date": date})
    if not doc or 'seconds_data' not in doc:
        raise HTTPException(status_code=404, detail="Invalid date or no seconds_data found.")

    try:
        times = [item['time'] for item in doc['seconds_data']]
        nifty_values = [item['NIFTY'] for item in doc['seconds_data']]
        data = pd.Series(nifty_values)

        delta = data.diff()
        gain = delta.where(delta > 0, 0.0)
        loss = -delta.where(delta < 0, 0.0)

        avg_gain = gain.rolling(window=span, min_periods=span).mean()
        avg_loss = loss.rolling(window=span, min_periods=span).mean()

        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))

        rsi_data = [
            {"time": times[i], "RSI": round(rsi.iloc[i], 2)}
            for i in range(len(rsi))
            if not pd.isna(rsi.iloc[i])
        ]

        # rsi_data.sort(key=lambda x: x["time"])  # optional

        return rsi_data

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
