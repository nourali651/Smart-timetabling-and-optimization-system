from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import relationship
from app.core.database import Base


class Room(Base):
    __tablename__ = "rooms"

    id = Column(Integer, primary_key=True, index=True)

    # From CSV
    room_id = Column(String, nullable=True)   # e.g. 302
    name = Column(String, nullable=False)     # e.g. Classroom_5
    kind = Column(String, nullable=True)      # e.g. CLASS, LAB, HALL

    # Dataset isolation
    dataset_id = Column(Integer, ForeignKey("datasets.id"), nullable=False)

    # Relationships
    dataset = relationship("Dataset", back_populates="rooms")
    schedules = relationship("Schedule", back_populates="room")
