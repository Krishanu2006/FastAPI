from fastapi import APIRouter,Query,HTTPException
from db import collection

router = APIRouter()

interval_map={
    "1sec":1,
    "30sec":30,
    "1min":60,
    "5min":300
}

@router.get("/nifty-candles")
def get_candle_chart(date:str = Query(...),interval:str = Query(...)):
    seconds = interval_map.get(interval)
    if seconds is None:
        raise HTTPException(status_code=404,detail="Not a correct interval")
    doc = collection.find_one({"date":date})
    if doc is None:
        raise HTTPException(status_code=404,detail="No data")
    data = [
        {
            "time":item["time"],
            "open":item.get("open"),
            "high":item.get("high"),
            "low":item.get("low"),
            "close":item.get("close")
        }
        for item in doc["seconds_data"][::seconds]
        if all(k in item for k in ["open","high","low","close"])
    ]
    return data