from fastapi import FastAPI, Depends, Query, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.sessions import SessionMiddleware
from sqlalchemy.orm import Session
import logging, traceback
import numpy as np
from pymongo import MongoClient
import os
from dotenv import load_dotenv

# Local imports
from database import SessionLocal
from schemas import RegisterModel, LoginModel
from crud import login_user, get_user, register_user
from indicators import sma, ema, bb, rsi, macd
import nifty

load_dotenv(".env")
app = FastAPI()

# ✅ Enable Sessions (only once!)
app.add_middleware(SessionMiddleware, secret_key="dkrishanu2006")
allow_origins = os.getenv("ALLOW_ORIGINS", "")
allow_origins_list = [origin.strip() for origin in allow_origins.split(",") if origin.strip()]

# ✅ Fix CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_db():
    db = SessionLocal()
    try: yield db
    finally: db.close()

@app.post("/register")
def register(user: RegisterModel, db: Session = Depends(get_db)):
    success, message = register_user(user, db)
    return {"status": 1 if success else 0, "message": message}

@app.post("/login")
def login(data: LoginModel, request: Request, db: Session = Depends(get_db)):
    user_id, msg = login_user(data.username_or_email, data.password, db)

    if user_id:
        user_data = get_user(user_id, db)
        print("USER DATA:", user_data)  # Debug

        request.session["user_id"] = user_id
        request.session["username"] = user_data.get("username", "Unknown")

        return {"status": 1, "user": user_data}

    return {"status": 0, "message": msg}


@app.get("/me")
def get_current_user(request: Request):
    user = request.session.get("username")
    return {"logged_in": bool(user), "username": user}

@app.post("/logout")
def logout(request: Request):
    request.session.clear()
    return {"message": "Logged out"}

# MongoDB Config + Routes below...
app.include_router(sma.router)
app.include_router(ema.router)
app.include_router(bb.router)
app.include_router(rsi.router)
app.include_router(macd.router)
app.include_router(nifty.router)
