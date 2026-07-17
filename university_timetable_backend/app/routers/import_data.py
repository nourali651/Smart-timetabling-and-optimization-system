from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
import csv
import io

from app.core.database import get_db
from app.dependencies import get_current_user
from app.models.users import User
from app.models.datasets import Dataset

from app.services.csv_importer.levels import import_levels_csv
from app.services.csv_importer.groups import import_groups_csv
from app.services.csv_importer.subgroups import import_subgroups_csv
from app.services.csv_importer.staff import import_staff_csv
from app.services.csv_importer.doctors import import_doctors_csv
from app.services.csv_importer.assistant_lecturers import import_assistant_lecturers_csv
from app.services.csv_importer.rooms import import_rooms_csv
from app.services.csv_importer.periods import import_periods_csv
from app.services.csv_importer.staff_availability import import_staff_availability_csv


router = APIRouter(prefix="/import", tags=["import"])


# ===========================
# EXPECTED CSV HEADERS
# ===========================
EXPECTED_HEADERS = {
    "levels": {"level", "total_num", "active_days_mask"},
    "groups": {"group_name", "level", "size","type"},
    "subgroups": {"subgroup_name", "level", "size", "group_name","track"},
    "staff": {"staff_member", "role"},
    "doctors": {"doctor_name", "course_code", "course_name", "level", "track"},
    "assistant_lecturers": {"staff_member","scientific_degree","course_name", "course_code", "level", "groups"},
    "rooms": {"room_id", "name", "kind"},
    "periods": {"day_of_week", "slot_index", "start_time", "end_time"},
    "staff_availability": {"staff_name", "day_of_week"},
}


# ===========================
# HEADER HELPERS
# ===========================
def normalize_headers(headers: List[str]) -> List[str]:
    return [h.strip().lstrip("\ufeff") for h in headers]


def has_duplicate_headers(headers: List[str]) -> bool:
    return len(headers) != len(set(headers))


@router.post("/upload")
async def upload_csv_files(
    dataset_id: int,
    files: List[UploadFile] = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # 1️⃣ Verify dataset ownership
    dataset = (
        db.query(Dataset)
        .filter(
            Dataset.id == dataset_id,
            Dataset.user_id == current_user.id,
        )
        .first()
    )

    if not dataset:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found or not owned by user",
        )

    # 2️⃣ Process uploaded CSV files
    for file in files:
        table_name = file.filename.replace(".csv", "").lower()

        content = await file.read()
        reader = csv.DictReader(io.StringIO(content.decode("utf-8")))

        if not reader.fieldnames:
            raise HTTPException(
                status_code=400,
                detail=(
                    "Invalid CSV format. Please upload the CSV files exactly as "
                    "provided "
                    "without modifying column names or number."
                ),
            )

        normalized_headers = normalize_headers(reader.fieldnames)

        # ❌ Duplicate columns
        if has_duplicate_headers(normalized_headers):
            raise HTTPException(
                status_code=400,
                detail=(
                    "Invalid CSV format. Please upload the CSV files exactly as "
                    "provided "
                    "without modifying column names or number."
                ),
            )

        expected = EXPECTED_HEADERS.get(table_name)
        if not expected:
            raise HTTPException(
                status_code=400,
                detail=(
                    "Invalid CSV format. Please upload the CSV files exactly as "
                    "provided "
                    "without modifying column names or number."
                ),
            )

        received = set(normalized_headers)

        # ❌ Missing / extra / wrong columns
        if received != expected:
            raise HTTPException(
                status_code=400,
                detail=(
                    "Invalid CSV format. Please upload the CSV files exactly as "
                    "provided "
                    "without modifying column names or number."
                ),
            )

        # 3️⃣ Dispatch to importer
        if table_name == "levels":
            import_levels_csv(reader=reader, db=db, dataset_id=dataset_id)

        elif table_name == "groups":
            import_groups_csv(reader=reader, db=db, dataset_id=dataset_id)

        elif table_name == "subgroups":
            import_subgroups_csv(reader=reader, db=db, dataset_id=dataset_id)

        elif table_name == "staff":
            import_staff_csv(reader=reader, db=db, dataset_id=dataset_id)

        elif table_name == "doctors":
            import_doctors_csv(reader=reader, db=db, dataset_id=dataset_id)

        elif table_name == "assistant_lecturers":
            import_assistant_lecturers_csv(reader=reader, db=db, dataset_id=dataset_id)

        elif table_name == "rooms":
            import_rooms_csv(reader=reader, db=db, dataset_id=dataset_id)

        elif table_name == "periods":
            import_periods_csv(reader=reader, db=db, dataset_id=dataset_id)

        elif table_name == "staff_availability":
            import_staff_availability_csv(reader=reader, db=db, dataset_id=dataset_id)

    return {"message": "CSV files imported successfully"}
