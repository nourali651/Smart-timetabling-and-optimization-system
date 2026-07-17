from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import relationship
from app.core.database import Base

class AssistantLecturer(Base):
    __tablename__ = "assistant_lecturers"

    id = Column(Integer, primary_key=True, index=True)
    staff_member = Column(String, nullable=False)
    scientific_degree = Column(String, nullable=True)
    staff_id = Column(Integer, ForeignKey("staff.id"), nullable=True)
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=True)
    course_code = Column(String, nullable=True)
    course_name = Column(String, nullable=True)
    level_id = Column(Integer, ForeignKey("levels.id"), nullable=True)
    groups = Column(String, nullable=True)
    dataset_id = Column(Integer, ForeignKey("datasets.id"), nullable=False)

    dataset = relationship("Dataset", back_populates="assistant_lecturers")
    staff = relationship("Staff", back_populates="assistant")
    level = relationship("Level", back_populates="assistant_lecturers")
    course = relationship("Course", back_populates="assistants")
