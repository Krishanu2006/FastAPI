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
    slider_days: int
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

@router.post("/strategy-expiry-payoff")
def strategy_expiry_payoff(req: StrategyRequest):

    doc = nifty_collection.find_one({"date": req.date})
    if not doc:
        return {"error": "Date not found"}

    prices = [x["NIFTY"] for x in doc.get("seconds_data", []) if x.get("NIFTY")]
    if not prices:
        return {"error": "No NIFTY data"}

    entry_spot = prices[-1]

    formatted_date = format_date(req.date)
    indiavix_data = indiavix_collection.find_one({"Date ": formatted_date})
    if not indiavix_data:
        return {"error": "No VIX data"}

    sigma = max(indiavix_data["Close "] / 100, 0.0001)
    r = 0.066

    # ---- ENTRY PREMIUM (same as before) ----
    legs = []
    for leg in req.legs:
        T = max(leg.expiry_days / 365, 0.0001)

        bs_price = black_scholes(
            entry_spot,
            leg.strike,
            T,
            r,
            sigma,
            "call" if leg.option_type == OptionType.CE else "put"
        )

        premium = bs_price * leg.lot * LOT_SIZE
        legs.append({**leg.dict(), 
        "bs_price": bs_price,
        "premium": premium})
    
    net_price = 0
    gross_premium = 0
    for leg in legs:
        direction = 1 if leg["side"] == Side.Buy else -1
        net_price+=direction*leg["bs_price"]
        gross_premium += leg["premium"]
    net_premium = net_price*LOT_SIZE
    atm = int(entry_spot // 100) * 100
    spot_range = range(atm - 3000, atm + 3000 + 25, 25)

    payoff_2d = []
    combined_pnl = [0] * len(spot_range)

    for leg in legs:

        leg_pnl = []

        for i, S in enumerate(spot_range):

            qty = leg["lot"] * LOT_SIZE
            K = leg["strike"]

            if leg["option_type"] == "CE":
                value = max(0, S - K) * qty
            else:
                value = max(0, K - S) * qty

            pnl = value - leg["premium"]

            if leg["side"] == "Sell":
                pnl = -pnl

            leg_pnl.append(pnl)
            combined_pnl[i] += pnl

        payoff_2d.append(leg_pnl)

    return {
        "spot_prices": list(spot_range),
        "payoff": combined_pnl,  
        "breakevens": breakevens(
            [{"spot": s, "pnl": p} for s, p in zip(spot_range, combined_pnl)]
        ),
        "max_profit": max(payoff_2d),
        "max_loss": min(payoff_2d),
        "price": round(abs(net_price), 2),
        "price_type": "Pay" if net_price > 0 else "Receive",
        "premium": round(abs(net_premium)),
        "premium_type": "Pay" if net_premium > 0 else "Receive",
        "gross_premium": round(gross_premium, 2)
    }
@router.post("/strategy-mtm-payoff")
def strategy_mtm_payoff(req: StrategyRequest):

    doc = nifty_collection.find_one({"date": req.date})
    if not doc:
        return {"error": "Date not found"}

    prices = [x["NIFTY"] for x in doc.get("seconds_data", []) if x.get("NIFTY")]
    if not prices:
        return {"error": "No NIFTY data"}

    entry_spot = prices[-1]

    formatted_date = format_date(req.date)
    indiavix_data = indiavix_collection.find_one({"Date ": formatted_date})
    if not indiavix_data:
        return {"error": "No VIX data"}

    sigma = max(indiavix_data["Close "] / 100, 0.0001)
    r = 0.066

    # ---- ENTRY PREMIUM (same as before) ----
    legs = []
    for leg in req.legs:
        T_entry = max(leg.expiry_days / 365, 0.0001)

        bs_price = black_scholes(
            entry_spot,
            leg.strike,
            T_entry,
            r,
            sigma,
            "call" if leg.option_type == OptionType.CE else "put"
        )

        premium = bs_price * leg.lot * LOT_SIZE
        legs.append({**leg.dict(), "premium": premium})

    atm = int(entry_spot // 100) * 100
    spot_range = range(atm - 3000, atm + 3000 + 25, 25)

    combined_mtm = [0] * len(spot_range)

    for leg in legs:
        for i, S in enumerate(spot_range):

            qty = leg["lot"] * LOT_SIZE
            K = leg["strike"]
            remaining_days = leg["expiry_days"] - req.slider_days

            if remaining_days <= 0:
                if leg["option_type"] == OptionType.CE:
                    value = max(0, S - K) * qty
                else:
                    value = max(0, K - S) * qty
            else:
                T = remaining_days / 365
                bs_price = black_scholes(
                    S,
                    K,
                    T,
                    r,
                    sigma,
                    "call" if leg["option_type"] == OptionType.CE else "put"
                )
                value = bs_price * qty

            direction = 1 if leg["side"] == Side.Buy else -1
            pnl = direction * (value - leg["premium"])

            combined_mtm[i] += pnl

    return {
        "spot_prices": list(spot_range),
        "mtm_payoff": combined_mtm
    }