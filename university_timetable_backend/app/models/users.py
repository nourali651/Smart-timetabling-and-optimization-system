from sqlalchemy import Column, Integer, String, DateTime, func, ForeignKey
from sqlalchemy.orm import relationship
from app.core.database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)

    # 🔥 username بدل email (student ID أو email)
    username = Column(String(255), unique=True, nullable=False, index=True)

    password_hash = Column(String, nullable=False)

    # 🔥 role: admin / student
    role = Column(String(20), nullable=False)

    # 🧑‍🎓 للطلاب فقط
    level_id = Column(Integer, nullable=True)
    track = Column(String(50), nullable=True)

    # 🔥 ربط الطالب بالـ dataset
    dataset_id = Column(Integer, ForeignKey("datasets.id"), nullable=True)

    created_at = Column(DateTime, server_default=func.now())

    # العلاقات
    datasets = relationship(
    "Dataset",
    back_populates="user",
    foreign_keys="[Dataset.user_id]"
)
