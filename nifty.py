from fastapi import APIRouter, HTTPException
import pymysql
import pandas as pd
import traceback
import os
from dotenv import load_dotenv

# Load env variables
load_dotenv()

router = APIRouter()

def get_connection():
    return pymysql.connect(
        host=os.getenv("DB_HOST"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),   
        database=os.getenv("DB_NAME"),
        port=int(os.getenv("DB_PORT"))
    )

@router.get("/nifty")
def get_nifty():
    try:
        conn = get_connection()
        query = """
            SELECT 
                `Sl. No.` AS sl_no,
                `Company` AS company,
                `Industry` AS industry,
                `Market Cap` AS market_cap,
                `Symbol` AS symbol,
                `Weightage` AS weightage
            FROM nifty
        """
        df = pd.read_sql(query, conn)
        conn.close()

        # Wrap in { "data": [...] } so frontend expects the right shape
        return {"data": df.to_dict(orient="records")}
    except Exception as e:
        print("ERROR in /nifty:", str(e))
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"Database error: {e}")
