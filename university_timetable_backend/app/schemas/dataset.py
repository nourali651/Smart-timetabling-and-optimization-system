from pydantic import BaseModel
from datetime import datetime

class DatasetCreate(BaseModel):
    name: str  # optional: dataset name

class DatasetOut(BaseModel):
    id: int
    user_id: int
    created_at: datetime

    class Config:
        orm_mode = True
