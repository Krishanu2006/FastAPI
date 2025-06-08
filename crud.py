from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from passlib.hash import bcrypt
from database import USER
from datetime import datetime
from sqlalchemy.exc import IntegrityError



def login_user(email_or_username: str, password: str, db: Session):
    user = db.query(USER).filter(USER.c.email == email_or_username).first()

    if not user:
        return None, "User not found"
    if user["active"] == "inactive":
        return None, "User is inactive"
    if user["active"] == "deleted":
        return None, "User is deleted"
    if not bcrypt.verify(password, user["password"]):
        return None, "Invalid password"

    return user["slno"], "Login successful"

def get_user(user_id: int, db: Session):
    user = db.query(USER).filter(USER.c.slno == user_id).first()
    if user and user["active"] == 1:
        return {
            "id": user["slno"],
            "fname": user["fname"],
            "lname": user["lname"],
            "email": user["email"],
            "thumb": user["thumb"],
            "about": user["about"]
        }
    return None



def register_user(user, db):
    print("Registering user:", user.dict()) 
    now = datetime.utcnow()
    insert_stmt = USER.insert().values(
        username=user.username,
        password=user.password,
        email=user.email,
        fname=user.fname,
        lname=user.lname,
        registration_date=now,
        last_login=now,  # Use now instead of None
        active='active'
    )

    try:
        db.execute(insert_stmt)
        db.commit()
        return True, "User registered successfully"
    except IntegrityError:
        db.rollback()
        return False, "Username or email already exists"
=======
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from passlib.hash import bcrypt
from database import USER
from datetime import datetime
from sqlalchemy.exc import IntegrityError



def login_user(email_or_username: str, password: str, db: Session):
    user = db.query(USER).filter(USER.c.email == email_or_username).first()

    if not user:
        return None, "User not found"
    if user["active"] == "inactive":
        return None, "User is inactive"
    if user["active"] == "deleted":
        return None, "User is deleted"
    if not bcrypt.verify(password, user["password"]):
        return None, "Invalid password"

    return user["slno"], "Login successful"

def get_user(user_id: int, db: Session):
    user = db.query(USER).filter(USER.c.slno == user_id).first()
    if user and user["active"] == 1:
        return {
            "id": user["slno"],
            "fname": user["fname"],
            "lname": user["lname"],
            "email": user["email"],
            "thumb": user["thumb"],
            "about": user["about"]
        }
    return None



def register_user(user, db):
    now = datetime.utcnow()
    insert_stmt = USER.insert().values(
        username=user.username,
        password=user.password,
        email=user.email,
        fname=user.fname,
        lname=user.lname,
        registration_date=now,
        last_login=now,  # Use now instead of None
        active='active'
    )

    try:
        db.execute(insert_stmt)
        db.commit()
        return True, "User registered successfully"
    except IntegrityError:
        db.rollback()
        return False, "Username or email already exists"
>>>>>>> 114b374ab6ffd19a1736774eaa4a610b4625ceb2
