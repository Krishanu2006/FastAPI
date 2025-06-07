# Pydantic schemas
from pydantic import BaseModel


class RegisterModel(BaseModel):
    fname: str
    lname: str
    email: str
    password: str
    username: str

class LoginModel(BaseModel):
    username_or_email: str
    password: str