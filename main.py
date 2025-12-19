from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.sessions import SessionMiddleware
from sqlalchemy.orm import Session
import os
from dotenv import load_dotenv

# Local imports
from database import SessionLocal
from schemas import RegisterModel, LoginModel
from crud import login_user, get_user, register_user
from chart import linechart,candlechart
from indicators import sma, ema, bb, rsi, macd
import nifty,callput

# Load environment variables
load_dotenv()

app = FastAPI()

# Session middleware
app.add_middleware(SessionMiddleware, secret_key="dkrishanu2006")

# CORS setup
allow_origins_env = os.getenv("ALLOW_ORIGINS", "")
allow_origins = [origin.strip() for origin in allow_origins_env.split(",") if origin.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# DB dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Register
@app.post("/register")
def register(user: RegisterModel, db: Session = Depends(get_db)):
    success, message = register_user(user, db)
    return {"status": 1 if success else 0, "message": message}


# Login
@app.post("/login")
def login(data: LoginModel, request: Request, db: Session = Depends(get_db)):
    user_id, msg = login_user(data.username_or_email, data.password, db)

    if user_id:
        user_data = get_user(user_id, db)
        print("USER DATA:", user_data)  # Debug

        # 🧩 Save session fields that actually exist
        request.session["user_id"] = user_id
        request.session["username"] = (
            user_data.get("username")
            or user_data.get("fname")
            or user_data.get("email")
            or "User"
        )

        return {"status": 1, "user": user_data}

    return {"status": 0, "message": msg}


# Check-session (used by DropDown.jsx)
@app.get("/check-session")
async def check_session(request: Request):
    user_id = request.session.get("user_id")
    username = request.session.get("username")
    if user_id and username:
        return {"loggedIn": True, "user": username}
    return {"loggedIn": False}



# /me endpoint (used after login)
@app.get("/me")
def get_current_user(request: Request):
    username = request.session.get("username")
    if not username:
        return {"logged_in": False, "username": None}
    return {"logged_in": True, "username": username}


# Logout
@app.post("/logout")
def logout(request: Request):
    request.session.clear()
    return {"message": "Logged out"}

#Include chart details
app.include_router(linechart.router)
app.include_router(candlechart.router)
# Include routers
app.include_router(sma.router)
app.include_router(ema.router)
app.include_router(bb.router)
app.include_router(rsi.router)
app.include_router(macd.router)
app.include_router(nifty.router)
app.include_router(callput.router)
