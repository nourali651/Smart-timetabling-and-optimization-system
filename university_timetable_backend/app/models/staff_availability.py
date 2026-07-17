from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import relationship
from app.core.database import Base

class StaffAvailability(Base):
    __tablename__ = "staff_availability"

    staff_name = Column(String, nullable=False)
    staff_id = Column(Integer, ForeignKey("staff.id"), primary_key=True)
    day_of_week = Column(String, primary_key=True)
    dataset_id = Column(Integer, ForeignKey("datasets.id"), primary_key=True)

    dataset = relationship("Dataset", back_populates="staff_availability")
    staff = relationship("Staff", back_populates="availability")
