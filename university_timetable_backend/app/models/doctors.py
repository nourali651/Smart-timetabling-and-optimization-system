from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import relationship
from app.core.database import Base


class Doctor(Base):
    __tablename__ = "doctors"

    id = Column(Integer, primary_key=True, index=True)

    doctor_name = Column(String, nullable=False)

    staff_id = Column(Integer, ForeignKey("staff.id"), nullable=True)
    level_id = Column(Integer, ForeignKey("levels.id"), nullable=True)

    course_code = Column(String, nullable=True)
    course_name = Column(String, nullable=True)
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=True)

    # ✅ NEW — department / track (ai, bio, cyber, etc.)
    track = Column(String, nullable=True)

    dataset_id = Column(Integer, ForeignKey("datasets.id"), nullable=False)

    # Relationships
    dataset = relationship("Dataset", back_populates="doctors")
    staff = relationship("Staff", back_populates="doctor")
    level = relationship("Level", back_populates="doctors")
    course = relationship("Course", back_populates="doctors")
