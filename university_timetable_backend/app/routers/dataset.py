from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.datasets import Dataset
from app.dependencies import get_current_user
from app.models.users import User

router = APIRouter(prefix="", tags=["datasets"])

@router.post("/create")
def create_dataset(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Create a new dataset for the logged-in user.
    """
    new_dataset = Dataset(user_id=current_user.id)
    db.add(new_dataset)
    db.commit()
    db.refresh(new_dataset)

    return {
        "message": "Dataset created successfully",
        "dataset_id": new_dataset.id
    }
