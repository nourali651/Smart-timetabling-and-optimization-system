from sqlalchemy import Column, Integer
from app.core.database import Base

from pydantic import BaseModel
from typing import List, Dict, Any


class StudentSelection(Base):
    __tablename__ = "student_selections"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False)
    course_id = Column(Integer, nullable=False)
    group_id = Column(Integer)
    subgroup_id = Column(Integer)


class OptimizationRequest(BaseModel):
    courses: List[Dict[str, Any]]
    preference: str