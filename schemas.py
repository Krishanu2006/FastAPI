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
=======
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
>>>>>>> 114b374ab6ffd19a1736774eaa4a610b4625ceb2
    password: str