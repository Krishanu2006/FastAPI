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

    formatted_date = format_date(req.date)
    indiavix_data = indiavix_collection.find_one({"Date ": formatted_date})
    if not indiavix_data:
        return {"error": "No India VIX data available"}

    sigma = max(indiavix_data["Close "] / 100, 0.0001)
    r = 0.066
    legs_with_premium = []

    for leg in req.legs:
        remaining_days = max(leg.expiry_days - req.slider_days,0)
        T = max(remaining_days / 365, 0.0001)

        bs_price = black_scholes(
            entry_spot,
            leg.strike,
            T,
            r,
            sigma,
            "call" if leg.option_type == OptionType.CE else "put"
        )

        premium = bs_price * leg.lot * LOT_SIZE

        legs_with_premium.append({
            **leg.dict(),
            "premium": premium
        })
    T_sigma = 20 / 365
    one_sigma = entry_spot * sigma * (T_sigma ** 0.5)
    two_sigma = 2 * one_sigma

    sigma_levels = {
        "plus_1": round(entry_spot + one_sigma, 2),
        "minus_1": round(entry_spot - one_sigma, 2),
        "plus_2": round(entry_spot + two_sigma, 2),
        "minus_2": round(entry_spot - two_sigma, 2),
    }
    atm = int(entry_spot // 100) * 100
    start = atm - 3000
    end = atm + 3000
    step = 25

    final_expiry_days = max(leg["expiry_days"] for leg in legs_with_premium)

    spot_prices = []
    payoff = []      # payoff at FINAL expiry
    bs_payoff = []   # MTM today (spot shock)

    for S in range(start, end + step, step):

        total_expiry_pnl = 0.0
        total_bs_pnl = 0.0

        for leg in legs_with_premium:

            qty = leg["lot"] * LOT_SIZE
            K = leg["strike"]
            premium = leg["premium"]
            remaining_days = final_expiry_days - leg["expiry_days"]
            remaining_T = max(remaining_days / 365, 0)

            if remaining_T == 0:
                if leg["option_type"] == OptionType.CE:
                    value = max(0, S - K) * qty
                else:
                    value = max(0, K - S) * qty
            else:
                bs_price_future = black_scholes(
                    S,
                    K,
                    remaining_T,
                    r,
                    sigma,
                    "call" if leg["option_type"] == OptionType.CE else "put"
                )
                value = bs_price_future * qty

            leg_expiry_pnl = value - premium

            if leg["side"] == Side.Sell:
                leg_expiry_pnl = -leg_expiry_pnl

            total_expiry_pnl += leg_expiry_pnl
            T_today = max(leg["expiry_days"] / 365, 0.0001)

            bs_price_today = black_scholes(
                S,
                K,
                T_today,
                r,
                sigma,
                "call" if leg["option_type"] == OptionType.CE else "put"
            )

            mtm_value = bs_price_today * qty
            leg_bs_pnl = mtm_value - premium

            if leg["side"] == Side.Sell:
                leg_bs_pnl = -leg_bs_pnl

            total_bs_pnl += leg_bs_pnl

        spot_prices.append(S)
        payoff.append(round(total_expiry_pnl, 2))
        bs_payoff.append(round(total_bs_pnl, 2))

    return {
        "spot": round(entry_spot, 2),
        "legs": legs_with_premium,
        "spot_prices": spot_prices,
        "payoff": payoff,         # Final expiry payoff
        "bs_payoff": bs_payoff,   # MTM today curve
        "sigma": sigma_levels,
        "breakevens": breakevens(
            [{"spot": s, "pnl": p} for s, p in zip(spot_prices, payoff)]
        ),
        "max_profit": max(payoff),
        "max_loss": min(payoff),
    }