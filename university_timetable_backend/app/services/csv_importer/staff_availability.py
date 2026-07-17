from sqlalchemy.orm import Session

from app.models.staff import Staff
from app.models.staff_availability import StaffAvailability
from app.services.csv_importer.common import normalize_string


def import_staff_availability_csv(*, reader, db: Session, dataset_id: int):
    """
    - Normalizes staff names and days
    - Prevents duplicates inside the CSV
    - Prevents duplicates on re-upload
    """

    seen = set()

    for row in reader:
        staff_name = normalize_string(row.get("staff_name"))
        day = normalize_string(row.get("day_of_week"))

        if not staff_name or not day:
            continue

        # 1️⃣ Find staff (normalized match)
        staff = (
            db.query(Staff)
            .filter(
                Staff.dataset_id == dataset_id,
                Staff.staff_member == staff_name,
            )
            .first()
        )

        if not staff:
            # Staff not found → skip safely
            continue

        # 2️⃣ Prevent duplicates inside the same CSV
        key = (staff.id, day)
        if key in seen:
            continue
        seen.add(key)

        # 3️⃣ Prevent duplicates on re-upload
        exists = (
            db.query(StaffAvailability)
            .filter(
                StaffAvailability.dataset_id == dataset_id,
                StaffAvailability.staff_id == staff.id,
                StaffAvailability.day_of_week == day,
            )
            .first()
        )

        if exists:
            continue

        # 4️⃣ Insert
        db.add(
            StaffAvailability(
                staff_id=staff.id,
                staff_name=staff_name,
                day_of_week=day,
                dataset_id=dataset_id,
            )
        )

    db.commit()
