import os
from fastapi import FastAPI,APIRouter,Query
from pymongo import MongoClient
from pydantic import BaseModel
from typing import List
import numpy as np
from scipy.stats import norm
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

router = APIRouter()

MONGO_URL = os.getenv("MONGO_URL")
MONGO_DB = os.getenv("MONGO_DB")
client = MongoClient(MONGO_URL)
db = client[MONGO_DB]
nifty_collection = db["NIFTY"]
indiavix_collection = db["INDIA_VIX"]

def format_date(date_str:str):
    return datetime.strptime(date_str,"%Y-%m-%d").strftime("%d-%b-%Y").upper()

def black_scholes(S,K,t,r,volatility,option_type):
    d1 = (np.log(S/K)+(r+volatility**2/2)*t)/(volatility*np.sqrt(t))
    d2 = d1-volatility*np.sqrt(t)

    if option_type=="call":
        price = S*norm.cdf(d1)-K*np.exp(-r*t)*norm.cdf(d2)
    elif option_type=="put":
        price = K*np.exp(-r*t)*norm.cdf(-d2)-S*norm.cdf(-d1)
    else:
        raise ValueError("Enter option type")
    return price

@router.get("/call-put")
def get_call_put_price(
    date: str = Query(...),
    strike_price: float = Query(...),
    expiry_time: int = Query(...)
):
    formatted_date = format_date(date)
    doc = nifty_collection.find_one({"date":date})
    if not doc:
        return {"error": f"No NIFTY data for date {date}"}

    seconds = doc.get("seconds_data",[])
    if not seconds:
        return {"error":"No seconds data available"}

    indiavix_data = indiavix_collection.find_one({"Date ": formatted_date})

    if not indiavix_data:
        return {"error":"No India VIX data available"}

    print("Formatted date:", formatted_date)
    print("VIX found:", indiavix_data)

    spot = seconds[-1]["NIFTY"]
    t = expiry_time / 365
    r = 0.066
    vix = indiavix_data["Close "] / 100

    if t <= 0 or vix <= 0:
        return {"error": "Invalid expiry time or VIX"}

    strikes = [strike_price + i * 50 for i in range(-30, 31)]
    call_put_price = []



    for s in strikes:
        call_put_price.append({
            "strike": s,
            "call": black_scholes(spot, s, t, r, vix, "call"),
            "put": black_scholes(spot, s, t, r, vix, "put")
        })

    return {
        "spot": spot,
        "volatility": vix,
        "days_to_expiry": expiry_time,
        "call_put": call_put_price
    }
