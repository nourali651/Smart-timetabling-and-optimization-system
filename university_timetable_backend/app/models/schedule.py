from sqlalchemy import Column, Integer, ForeignKey, String
from sqlalchemy.orm import relationship

from app.core.database import Base


class Schedule(Base):
    __tablename__ = "schedule"

    id = Column(Integer, primary_key=True, index=True)

    # Link to timetable version
    timetable_id = Column(Integer, ForeignKey("timetables.id"), nullable=False)

    # Dataset reference
    dataset_id = Column(Integer, ForeignKey("datasets.id"), nullable=False)

    course_id = Column(Integer, ForeignKey("courses.id"), nullable=True)

    doctor_id = Column(Integer, ForeignKey("doctors.id"), nullable=True)
    assistant_id = Column(Integer, ForeignKey("assistant_lecturers.id"), nullable=True)

    room_id = Column(Integer, ForeignKey("rooms.id"), nullable=True)
    period_id = Column(Integer, ForeignKey("periods.id"), nullable=True)

    group_id = Column(Integer, ForeignKey("groups.id"), nullable=True)
    subgroup_id = Column(Integer, ForeignKey("subgroups.id"), nullable=True)

    track = Column(String(50), nullable=True)

    # -----------------------------
    # Relationships
    # -----------------------------

    timetable = relationship("Timetable", back_populates="schedules")

    dataset = relationship("Dataset", back_populates="schedules")

    course = relationship("Course")

    doctor = relationship("Doctor")

    assistant = relationship("AssistantLecturer")

    room = relationship("Room", back_populates="schedules")

    period = relationship("Period", back_populates="schedules")

    group = relationship("Group", back_populates="schedules")

    subgroup = relationship("Subgroup")