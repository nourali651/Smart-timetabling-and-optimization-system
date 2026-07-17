from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.schemas.user import UserCreate, UserOut, UserLogin
from app.models.users import User
from app.dependencies import get_db, get_current_user
from passlib.context import CryptContext
from datetime import datetime, timedelta
from app.core.config import settings
from jose import jwt

router = APIRouter(tags=["auth"])

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# 🔐 Password utils
def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


# 🟢 Register — new users always get role="admin"
@router.post("/register", response_model=UserOut)
def register(user: UserCreate, db: Session = Depends(get_db)):
    existing_user = db.query(User).filter(User.username == user.username).first()

    if existing_user:
        raise HTTPException(status_code=400, detail="Username already registered")

    hashed_password = get_password_hash(user.password)

    new_user = User(
        username=user.username,
        password_hash=hashed_password,
        role="admin"  # All signups are admin by design
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return new_user


# 🔵 Login — returns redirect path based on role
@router.post("/login")
def login(user: UserLogin, db: Session = Depends(get_db)):
    db_user = db.query(User).filter(User.username == user.username).first()

    # ✅ FIX: use verify_password() instead of plain text comparison
    if not db_user or not verify_password(user.password, db_user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token_data = {
        "sub": db_user.username,
        "role": db_user.role,
        "exp": datetime.utcnow() + timedelta(hours=12)
    }

    token = jwt.encode(token_data, settings.SECRET_KEY, algorithm=settings.ALGORITHM)

    # ✅ Role-based redirect: tell the frontend where to go
    redirect_map = {
        "admin": "/upload",
        "student": "/student"
    }
    redirect_to = redirect_map.get(db_user.role, "/")

    return {
        "access_token": token,
        "token_type": "bearer",
        "role": db_user.role,
        "redirect_to": redirect_to  # ✅ Frontend uses this to navigate
    }


# 🧑‍💼 Get current user info
@router.get("/me", response_model=UserOut)
def read_current_user(current_user: User = Depends(get_current_user)):
    return current_user
