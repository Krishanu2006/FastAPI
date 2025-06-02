from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy import Column, Integer, String, create_engine
from sqlalchemy.orm import sessionmaker, declarative_base, Session
from passlib.hash import bcrypt

# Replace with your actual database name
DATABASE_URL = "mysql+pymysql://root:@localhost/finance"

# SQLAlchemy setup
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Database model
class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    fname = Column(String(50))
    lname = Column(String(50))
    email = Column(String(50), unique=True, index=True, nullable=False)
    password = Column(String(50), nullable=False)

# Pydantic schemas
class RegisterModel(BaseModel):
    fname: str
    lname: str
    email: str
    password: str

class LoginModel(BaseModel):
    username_or_email: str
    password: str

# FastAPI app
app = FastAPI()

# DB dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Register API
@app.post("/register")
def register(user: RegisterModel, db: Session = Depends(get_db)):
    existing_user = db.query(User).filter(User.email == user.email).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")

    hashed_password = bcrypt.hash(user.password)
    new_user = User(
        fname=user.fname,
        lname=user.lname,
        email=user.email,
        password=hashed_password
    )
    db.add(new_user)
    db.commit()
    return {"status": 1, "message": "User registered successfully"}

# Login API
@app.post("/login")
def login(data: LoginModel, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == data.username_or_email).first()
    if user and bcrypt.verify(data.password, user.password):
        return {
            "status": 1,
            "user": {
                "id": user.id,
                "fname": user.fname,
                "lname": user.lname,
                "email": user.email
            }
        }
    return {"status": 0, "message": "Invalid email or password"}
