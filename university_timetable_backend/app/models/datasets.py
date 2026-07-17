from sqlalchemy import Column, Integer, ForeignKey, DateTime, func
from sqlalchemy.orm import relationship

from app.core.database import Base


class Dataset(Base):
    __tablename__ = "datasets"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(Integer, ForeignKey("users.id"))

    created_at = Column(DateTime, server_default=func.now())

    # -----------------------------
    # Relationships
    # -----------------------------

    user = relationship(
        "User",
        back_populates="datasets",
        foreign_keys=[user_id]
    )

    levels = relationship("Level", back_populates="dataset")

    groups = relationship("Group", back_populates="dataset")

    subgroups = relationship("Subgroup", back_populates="dataset")

    staff = relationship("Staff", back_populates="dataset")

    doctors = relationship("Doctor", back_populates="dataset")

    assistant_lecturers = relationship("AssistantLecturer", back_populates="dataset")

    rooms = relationship("Room", back_populates="dataset")

    periods = relationship("Period", back_populates="dataset")

    courses = relationship("Course", back_populates="dataset")

    staff_availability = relationship("StaffAvailability", back_populates="dataset")

    schedules = relationship("Schedule", back_populates="dataset")

    # NEW: timetable versions for this dataset
    timetables = relationship(
        "Timetable",
        back_populates="dataset",
        cascade="all, delete-orphan"
    )