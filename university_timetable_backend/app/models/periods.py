from sqlalchemy import Column, Integer, String, Time, ForeignKey
from sqlalchemy.orm import relationship
from app.core.database import Base


class Period(Base):
    __tablename__ = "periods"

    id = Column(Integer, primary_key=True, index=True)

    day_of_week = Column(String, nullable=False)
    slot_index = Column(Integer, nullable=False)

    start_time = Column(Time, nullable=True)
    end_time = Column(Time, nullable=True)

    dataset_id = Column(Integer, ForeignKey("datasets.id"), nullable=False)

    # Relationships
    dataset = relationship("Dataset", back_populates="periods")
    schedules = relationship("Schedule", back_populates="period")
