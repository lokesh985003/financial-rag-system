from pydantic import BaseModel
class UserCreate(BaseModel):
    username: str
    email: str
    password: str
    role: str = "Client"
class UserLogin(BaseModel):
    username: str
    password: str