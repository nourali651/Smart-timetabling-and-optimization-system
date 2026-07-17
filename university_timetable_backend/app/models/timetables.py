from sqlalchemy import Column, Integer, Boolean, String, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime

from app.core.database import Base


class Timetable(Base):
    __tablename__ = "timetables"

    id = Column(Integer, primary_key=True, index=True)

    dataset_id = Column(Integer, ForeignKey("datasets.id"), nullable=False)

    version = Column(Integer, nullable=False)

    is_optimized = Column(Boolean, default=False)

    optimization_goal = Column(String(50), nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    dataset = relationship("Dataset", back_populates="timetables")

    schedules = relationship(
        "Schedule",
        back_populates="timetable",
        cascade="all, delete-orphan"
    )