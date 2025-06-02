from sqlalchemy.orm import Session
from passlib.hash import bcrypt
from database import User

def login_user(email_or_username: str, password: str, db: Session):
    user = db.query(User).filter(User.email == email_or_username).first()

    if not user:
        return None, "User not found"
    if user.status == 0:
        return None, "User is inactive"
    if user.status == -1:
        return None, "User is deleted"
    if not bcrypt.verify(password, user.password):
        return None, "Invalid password"
    
    return user.id, "Login successful"


def get_user(user_id: int, db: Session):
    user = db.query(User).filter(User.id == user_id).first()
    if user and user.status == 1:
        return {
            "id": user.id,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "email": user.email,
            "thumb": "",       # Placeholder: add real thumb column if needed
            "about": ""        # Placeholder: add real about column if needed
        }
    return None


def register_user(user_data, db: Session):
    existing = db.query(User).filter(User.email == user_data.email).first()
    if existing:
        return False, "Email already registered"

    hashed_password = bcrypt.hash(user_data.password)
    new_user = User(
        first_name=user_data.first_name,
        last_name=user_data.last_name,
        email=user_data.email,
        password=hashed_password,
        status=1
    )
    db.add(new_user)
    db.commit()
    return True, "User registered successfully"
