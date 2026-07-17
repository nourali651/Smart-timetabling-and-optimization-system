import csv
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.staff import Staff
from app.models.datasets import Dataset
from app.dependencies import get_current_user
from app.models.users import User

router = APIRouter(prefix="/staff", tags=["staff"])

@router.post("/upload-csv")
async def upload_staff_csv(
    dataset_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Verify dataset ownership
    dataset = db.query(Dataset).filter(Dataset.id == dataset_id, Dataset.user_id == current_user.id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found or not owned by user")

    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="File must be a CSV")

    content = await file.read()
    decoded = content.decode("utf-8").splitlines()
    reader = csv.DictReader(decoded)

    required_columns = {"staff_member", "role"}
    if not required_columns.issubset(reader.fieldnames):
        raise HTTPException(
            status_code=400,
            detail=f"CSV must contain columns: {required_columns}"
        )

    added = 0
    to_add = []
    for row in reader:
        staff_obj = Staff(
            staff_member=row["staff_member"],
            role=row["role"],
            dataset_id=dataset_id
        )
        to_add.append(staff_obj)
        added += 1

    db.add_all(to_add)
    db.commit()

    return {"message": f"{added} staff members added successfully"}
