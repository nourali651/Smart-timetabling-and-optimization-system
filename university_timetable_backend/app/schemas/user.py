from pydantic import BaseModel
from typing import Optional


# ✅ FIX: Use username (not email) to match the DB model
class UserCreate(BaseModel):
    username: str
    password: str


class UserOut(BaseModel):
    id: int
    username: str
    role: str
    level_id: Optional[int] = None
    track: Optional[str] = None

    class Config:
        orm_mode = True


class UserLogin(BaseModel):
    username: str
    password: str
