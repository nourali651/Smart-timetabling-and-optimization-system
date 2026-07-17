from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import relationship
from app.core.database import Base

class Staff(Base):
    __tablename__ = "staff"

    id = Column(Integer, primary_key=True, index=True)
    staff_member = Column(String, nullable=False)
    role = Column(String, nullable=True)
    dataset_id = Column(Integer, ForeignKey("datasets.id"), nullable=False)

    dataset = relationship("Dataset", back_populates="staff")
    doctor = relationship("Doctor", uselist=False, back_populates="staff")
    assistant = relationship("AssistantLecturer", uselist=False, back_populates="staff")
    availability = relationship("StaffAvailability", back_populates="staff", cascade="all, delete-orphan")
