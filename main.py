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
    allow_origins=["http://localhost:3000"],  # React dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# DB session dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Register API
@main.post("/register")
def register(user: RegisterModel, db: Session = Depends(get_db)):
    try:
        success, message = register_user(user, db)
        return {"status": 1 if success else 0, "message": message}
    except Exception as e:
        logging.error(traceback.format_exc())
        return {"status": 0, "message": str(e)}


# Login API
@main.post("/login")
def login(data: LoginModel, db: Session = Depends(get_db)):
    user_id, msg = login_user(data.username_or_email, data.password, db)
    if user_id:
        user_data = get_user(user_id, db)
        return {"status": 1, "user": user_data}
    return {"status": 0, "message": msg}
=======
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
    allow_origins=["http://localhost:3000"],  # React dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# DB session dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Register API
@main.post("/register")
def register(user: RegisterModel, db: Session = Depends(get_db)):
    try:
        success, message = register_user(user, db)
        return {"status": 1 if success else 0, "message": message}
    except Exception as e:
        logging.error(traceback.format_exc())
        return {"status": 0, "message": str(e)}


# Login API
@main.post("/login")
def login(data: LoginModel, db: Session = Depends(get_db)):
    user_id, msg = login_user(data.username_or_email, data.password, db)
    if user_id:
        user_data = get_user(user_id, db)
        return {"status": 1, "user": user_data}
    return {"status": 0, "message": msg}
>>>>>>> 114b374ab6ffd19a1736774eaa4a610b4625ceb2
