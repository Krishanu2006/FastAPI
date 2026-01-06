import os
from fastapi import APIRouter
from pymongo import MongoClient
from pydantic import BaseModel
from typing import List
from dotenv import load_dotenv
from enum import Enum
from datetime import datetime
from services.option_pricing import black_scholes
load_dotenv()
router = APIRouter()

MONGO_URL = os.getenv("MONGO_URL")
MONGO_DB = os.getenv("MONGO_DB")

client = MongoClient(MONGO_URL)
db = client[MONGO_DB]

nifty_collection = db["NIFTY"]
indiavix_collection = db["INDIA_VIX"]

class OptionType(str, Enum):
    CE = "CE"
    PE = "PE"

class Side(str, Enum):
    Buy = "Buy"
    Sell = "Sell"

class OptionLeg(BaseModel):
    strike: float
    expiry_days: int
    option_type: OptionType
    side: Side
    lot: int

class StrategyRequest(BaseModel):
    date: str
    legs: List[OptionLeg]
    
LOT_SIZE = 65

# def calculate_premium(entry_spot: float, leg: OptionLeg) -> float:
#     time_factor = leg.expiry_days / 30
#     base_premium = abs(entry_spot - leg.strike) * 0.3
#     premium = max(50, base_premium * time_factor)
#     return round(premium, 2)


def option_payoff(spot: float, leg: OptionLeg, premium: float) -> float:
    qty = leg.lot * LOT_SIZE

    if leg.option_type == OptionType.CE:
        intrinsic = max(0, spot - leg.strike)
    else:
        intrinsic = max(0, leg.strike - spot)
    intrinsic_value = intrinsic*qty
    pnl = (intrinsic_value - premium)
    return pnl if leg.side == Side.Buy else -pnl

def breakevens(data):
    bes = []
    for i in range(len(data) - 1):
        p1, p2 = data[i]["pnl"], data[i + 1]["pnl"]
        if p1 == 0:
            bes.append(data[i]["spot"])
        elif p1 * p2 < 0:
            s1, s2 = data[i]["spot"], data[i + 1]["spot"]
            be = s1 + (0 - p1) * (s2 - s1) / (p2 - p1)
            bes.append(round(be, 2))
    return bes
def format_date(date_str:str):
    return datetime.strptime(date_str,"%Y-%m-%d").strftime("%d-%b-%Y").upper()

@router.get("/nifty-date-price")
def get_nifty_date_price(date: str):
    doc = nifty_collection.find_one({"date": date})
    if not doc:
        return {"error": "Date not found"}

    seconds = doc.get("seconds_data", [])
    prices = [x["NIFTY"] for x in seconds if x.get("NIFTY")]

    if not prices:
        return {"error": "No NIFTY price data"}

    return {
        "date": date,
        "spot_price": prices[-1]
    }

@router.post("/strategy-payoff")
def get_strategy_payoff(req: StrategyRequest):
    doc = nifty_collection.find_one({"date": req.date})
    if not doc:
        return {"error": "Date not found"}

    seconds = doc.get("seconds_data", [])
    prices = [x["NIFTY"] for x in seconds if x.get("NIFTY")]

    if not prices:
        return {"error": "No NIFTY price data"}
    formatted_date = format_date(req.date)
    indiavix_data = indiavix_collection.find_one({"Date ": formatted_date})
    if not indiavix_data:
        return {"error": "No India VIX data available"}

    vix = indiavix_data["Close "] / 100
    entry_spot = prices[-1]
    rounded_off = int(entry_spot//100)*100
    start = rounded_off-3000
    end = rounded_off+3000
    step = 50
    r = 0.066
    legs_with_premium = []
    for leg in req.legs:
        t = leg.expiry_days/365
        option_price = black_scholes(
            entry_spot,
            leg.strike,
            t,
            r,
            vix,
            "call" if leg.option_type==OptionType.CE else "put"
        )
        premium = option_price*leg.lot*LOT_SIZE
        legs_with_premium.append({
            **leg.dict(),
            "option_price":round(option_price,2),
            "premium": round(premium,2)
        }
        )

    spot_prices = []
    payoff = []

    for s in range(start, end + step, step):
        total_pnl = 0
        for leg_data in legs_with_premium:
            leg = OptionLeg(**{k: leg_data[k] for k in leg_data if k != "premium"})
            total_pnl += option_payoff(s, leg, leg_data["premium"])
        spot_prices.append(s)
        payoff.append(round(total_pnl, 2))

    return {
        "spot": entry_spot,
        "legs": legs_with_premium,
        "spot_prices": spot_prices,
        "payoff": payoff,
        "breakevens": breakevens(
            [{"spot": s, "pnl": p} for s, p in zip(spot_prices, payoff)]
        ),
        "max_profit": max(payoff),
        "max_loss": min(payoff)
    }
