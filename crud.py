from sqlalchemy.orm import Session
from passlib.hash import bcrypt
from database import USER
from sqlalchemy import text

def login_user(email_or_username: str, password: str, db: Session):
    query = USER.select().where(
        (USER.c.email == email_or_username) | (USER.c.username == email_or_username)
    )
    result = db.execute(query).mappings().fetchone()
    if not result:
        return None, "User not found"
    print(f"{result}")
    # If active is integer 1=active, else inactive
    if result["active"]!="active":
        return None, "User is not active"
    print(f"{result}")
    if not bcrypt.verify(password, result["password"]):
        return None, "Invalid password"
    print(f"{result}")
    return result["slno"], "Login successful"


def get_user(user_id: int, db: Session):
    query = USER.select().where(USER.c.slno == user_id)
    user = db.execute(query).mappings().fetchone()

    if user and user["active"] == "active":
        return {
            "id": user["slno"],
            "fname": user["fname"],
            "lname": user["lname"],
            "email": user["email"],
            "thumb": user["thumb"],
            "about": user["about"]
        }

    return None

def register_user(user, db: Session):
    print("Crud 42")
    # Check if email already exists
    existing_email = db.execute(
        text("SELECT 1 FROM users WHERE email = :email"),
        {"email": user.email}
    ).fetchone()
    print(f"{existing_email}")
    # Check if username already exists
    existing_username = db.execute(
        text("SELECT 1 FROM users WHERE username = :username"),
        {"username": user.username}
    ).fetchone()
    print(f"{existing_username}")
    if existing_email and existing_username:
        return False, "Both email and username already exist"
    elif existing_email:
        return False, "Email already exists"
    elif existing_username:
        return False, "Username already exists"

    hashed_password = bcrypt.hash(user.password)

    db.execute(
        text("""
            INSERT INTO users (fname, lname, email, password, username)
            VALUES (:fname, :lname, :email, :password, :username)
        """),
        {
            "fname": user.fname,
            "lname": user.lname,
            "email": user.email,
            "password": hashed_password,
            "username": user.username
        }
    )
    db.commit()
    print("Crud 77")

    return True, "User registered successfully"
