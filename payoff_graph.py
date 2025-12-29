import os
from fastapi import APIRouter
from pymongo import MongoClient
from pydantic import BaseModel
from typing import List
from dotenv import load_dotenv
from enum import Enum
from datetime import datetime

load_dotenv()
router = APIRouter()

MONGO_URL = os.getenv("MONGO_URL")
MONGO_DB = os.getenv("MONGO_DB")

client = MongoClient(MONGO_URL)
db = client[MONGO_DB]

nifty_collection = db["NIFTY"]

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
    
LOT_SIZE = 50

def calculate_premium(entry_spot: float, leg: OptionLeg) -> float:
    time_factor = leg.expiry_days / 30
    base_premium = abs(entry_spot - leg.strike) * 0.3
    premium = max(50, base_premium * time_factor)
    return round(premium, 2)


def option_payoff(spot: float, leg: OptionLeg, premium: float) -> float:
    multiplier = leg.lot * LOT_SIZE

    if leg.option_type == OptionType.CE:
        intrinsic = max(0, spot - leg.strike)
    else:
        intrinsic = max(0, leg.strike - spot)

    pnl = (intrinsic - premium) * multiplier
    return pnl if leg.side == Side.Buy else -pnl

def breakevens(data):
    bes = []
    for i in range(len(data) - 1):
        if data[i]["pnl"] == 0 or data[i]["pnl"] * data[i + 1]["pnl"] < 0:
            bes.append(data[i]["spot"])
    return bes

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

    entry_spot = prices[-1]
    rounded_off = int(entry_spot//100)*100
    start = rounded_off-3000
    end = rounded_off+3000
    step = 50
    legs_with_premium = []
    for leg in req.legs:
        premium = calculate_premium(entry_spot,leg)
        legs_with_premium.append({
            **leg.dict(),
            "premium": premium
        })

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
