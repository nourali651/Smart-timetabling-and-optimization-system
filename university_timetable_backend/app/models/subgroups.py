from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import relationship
from app.core.database import Base

class Subgroup(Base):
    __tablename__ = "subgroups"

    id = Column(Integer, primary_key=True, index=True)
    subgroup_name = Column(String, nullable=False)

    level_id = Column(Integer, ForeignKey("levels.id"), nullable=True)
    group_id = Column(Integer, ForeignKey("groups.id"), nullable=True)

    size = Column(Integer, nullable=True)
    track = Column(String, nullable=True)  # <-- هنا العمود الجديد

    dataset_id = Column(Integer, ForeignKey("datasets.id"), nullable=False)

    dataset = relationship("Dataset", back_populates="subgroups")
    level = relationship("Level", back_populates="subgroups")
    group = relationship("Group", back_populates="subgroups")
