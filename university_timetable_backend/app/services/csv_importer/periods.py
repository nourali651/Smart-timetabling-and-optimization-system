from sqlalchemy.orm import Session
from datetime import datetime
from app.models.periods import Period
from app.services.csv_importer.common import normalize_string


def import_periods_csv(*, reader, db: Session, dataset_id: int):
    seen = set()

    for row in reader:
        day = normalize_string(row.get("day_of_week"))
        slot = int(row.get("slot_index"))

        key = (day, slot, dataset_id)
        if key in seen:
            continue
        seen.add(key)

        exists = db.query(Period).filter(
            Period.day_of_week == day,
            Period.slot_index == slot,
            Period.dataset_id == dataset_id
        ).first()
        if exists:
            continue

        db.add(Period(
            day_of_week=day,
            slot_index=slot,
            start_time=datetime.strptime(row["start_time"], "%H:%M").time(),
            end_time=datetime.strptime(row["end_time"], "%H:%M").time(),
            dataset_id=dataset_id
        ))

    db.commit()
