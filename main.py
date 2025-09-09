from fastapi import FastAPI, Depends, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
import logging, traceback
import numpy as np
from pymongo import MongoClient

# Local imports
from database import SessionLocal
from schemas import RegisterModel, LoginModel
from crud import login_user, get_user, register_user
from indicators import sma, ema, bb, rsi,macd

# ===================== APP INIT =====================
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://3.107.198.42:3000"],  # React dev server origin
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ===================== SQLAlchemy DB (Users) =====================
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.post("/register")
def register(user: RegisterModel, db: Session = Depends(get_db)):
    try:
        success, message = register_user(user, db)
        return {"status": 1 if success else 0, "message": message}
    except Exception:
        logging.error(traceback.format_exc())
        return {"status": 0, "message": "Internal server error"}

@app.post("/login")
def login(data: LoginModel, db: Session = Depends(get_db)):
    try:
        user_id, msg = login_user(data.username_or_email, data.password, db)
        if user_id:
            user_data = get_user(user_id, db)
            return {"status": 1, "user": user_data}
        return {"status": 0, "message": msg}
    except Exception:
        logging.error(traceback.format_exc())
        return {"status": 0, "message": "Internal server error"}

# ===================== MongoDB (NIFTY Data) =====================
client = MongoClient("mongodb://localhost:27017")
db_mongo = client["Nifty"]
collection = db_mongo["NIFTY"]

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

# ===================== Routers (Indicators) =====================
app.include_router(sma.router)
app.include_router(ema.router)
app.include_router(bb.router)
app.include_router(rsi.router)
app.include_router(macd.router)
