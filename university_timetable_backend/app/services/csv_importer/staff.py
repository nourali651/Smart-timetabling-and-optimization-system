from sqlalchemy.orm import Session
from app.models.staff import Staff
from app.services.csv_importer.common import normalize_string


def import_staff_csv(*, reader, db: Session, dataset_id: int):
    seen = set()

    for row in reader:
        name = normalize_string(row.get("staff_member"))
        role = normalize_string(row.get("role"))

        if not name:
            continue

        key = (name, dataset_id)
        if key in seen:
            continue
        seen.add(key)

        exists = db.query(Staff).filter(
            Staff.staff_member == name,
            Staff.dataset_id == dataset_id
        ).first()
        if exists:
            continue

        db.add(Staff(
            staff_member=name,
            role=role,
            dataset_id=dataset_id
        ))

    db.commit()
