from sqlalchemy import Column, Integer, String, ForeignKey, event
from sqlalchemy.orm import relationship
from app.core.database import Base


class Course(Base):
    __tablename__ = "courses"

    id = Column(Integer, primary_key=True, index=True)

    course_code = Column(String, nullable=False)
    course_name = Column(String, nullable=False)

    # NEW
    track = Column(String, nullable=True)  # "ai,cyber" or NULL

    level_id = Column(Integer, ForeignKey("levels.id"), nullable=False)
    dataset_id = Column(Integer, ForeignKey("datasets.id"), nullable=False)

    # Relationships
    dataset = relationship("Dataset", back_populates="courses")
    level = relationship("Level", back_populates="courses")

    doctors = relationship("Doctor", back_populates="course")
    assistants = relationship("AssistantLecturer", back_populates="course")


# ✅ NORMALIZATION HOOK (VERY IMPORTANT)
@event.listens_for(Course, "before_insert")
def normalize_course_before_insert(mapper, connection, target):
    # Normalize course code
    if target.course_code:
        target.course_code = target.course_code.replace(" ", "").lower()

    # Normalize track
    if target.track:
        target.track = target.track.replace(" ", "").lower()
