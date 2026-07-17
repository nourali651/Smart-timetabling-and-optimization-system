from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import relationship
from app.core.database import Base


class Group(Base):
    __tablename__ = "groups"

    id = Column(Integer, primary_key=True, index=True)

    group_name = Column(String, nullable=False)
    size = Column(Integer, nullable=True)

    level_id = Column(Integer, ForeignKey("levels.id"), nullable=False)
    dataset_id = Column(Integer, ForeignKey("datasets.id"), nullable=False)

    type = Column(String, nullable=False, default="group") 
    
    # Relationships
    dataset = relationship("Dataset", back_populates="groups")
    level = relationship("Level", back_populates="groups")

    subgroups = relationship(
        "Subgroup",
        back_populates="group",
        cascade="all, delete-orphan"
    )

    schedules = relationship("Schedule", back_populates="group")
