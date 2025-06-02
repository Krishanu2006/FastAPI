from fastapi import FastAPI, Depends
from sqlalchemy.orm import Session

from database import SessionLocal
from schemas import RegisterModel, LoginModel
from crud import login_user, get_user, register_user

app = FastAPI()

# DB session dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Register API
@app.post("/register")
def register(user: RegisterModel, db: Session = Depends(get_db)):
    success, message = register_user(user, db)
    return {"status": 1 if success else 0, "message": message}

# Login API
@app.post("/login")
def login(data: LoginModel, db: Session = Depends(get_db)):
    user_id, msg = login_user(data.username_or_email, data.password, db)
    if user_id:
        user_data = get_user(user_id, db)
        return {"status": 1, "user": user_data}
    return {"status": 0, "message": msg}
