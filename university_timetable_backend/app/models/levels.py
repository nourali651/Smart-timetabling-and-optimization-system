from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import relationship
from app.core.database import Base

class Level(Base):
    __tablename__ = "levels"

    id = Column(Integer, primary_key=True, index=True)
    level = Column(String, nullable=False)
    total_num = Column(Integer, nullable=True)
    active_days_mask = Column(String, nullable=True)
    dataset_id = Column(Integer, ForeignKey("datasets.id"), nullable=False)

    dataset = relationship("Dataset", back_populates="levels")
    groups = relationship("Group", back_populates="level")
    subgroups = relationship("Subgroup", back_populates="level")
    doctors = relationship("Doctor", back_populates="level")
    assistant_lecturers = relationship("AssistantLecturer", back_populates="level")
    courses = relationship("Course", back_populates="level")
