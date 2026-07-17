from pydantic import BaseModel

class StaffBase(BaseModel):
    staff_member: str
    role: str

class StaffCreate(StaffBase):
    pass

class StaffResponse(StaffBase):
    id: int

    class Config:
        orm_mode = True
