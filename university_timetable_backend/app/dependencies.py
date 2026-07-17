from fastapi import Depends, HTTPException, status
from fastapi.security import APIKeyHeader
from jose import JWTError, jwt
from sqlalchemy.orm import Session
from app.core.database import SessionLocal
from app.models.users import User
from app.core.config import settings
from typing import Generator

# Expect header: Authorization: Bearer <token>
auth_header = APIKeyHeader(name="Authorization", auto_error=False)

def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def _raise_cred_exc():
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

def get_current_user(
    authorization: str = Depends(auth_header),
    db: Session = Depends(get_db)
) -> User:

    if not authorization:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing Authorization header")

    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authorization header format")

    token = authorization.split(" ", 1)[1].strip()

    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])

        user_username: str = payload.get("sub")   # 👈 بدل email
        if user_username is None:
            raise _raise_cred_exc()

    except JWTError:
        raise _raise_cred_exc()

    user = db.query(User).filter(User.username == user_username).first()  # 👈 بدل email

    if user is None:
        raise _raise_cred_exc()

    return user
