from fastapi import FastAPI, Depends
from sqlalchemy.orm import Session
import logging
import traceback
from database import SessionLocal
from schemas import RegisterModel, LoginModel
from crud import login_user, get_user, register_user
from fastapi.middleware.cors import CORSMiddleware

main = FastAPI()

main.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # React dev server origin
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@main.post("/register")
def register(user: RegisterModel, db: Session = Depends(get_db)):
    try:
        success, message = register_user(user, db)
        return {"status": 1 if success else 0, "message": message}
    except Exception:
        logging.error(traceback.format_exc())
        return {"status": 0, "message": "Internal server error"}

@main.post("/login")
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
