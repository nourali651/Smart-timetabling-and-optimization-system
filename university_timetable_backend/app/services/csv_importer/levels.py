from sqlalchemy.orm import Session
from app.models.levels import Level
from app.services.csv_importer.common import normalize_string


def import_levels_csv(*, reader, db: Session, dataset_id: int):
    seen = set()

    for row in reader:
        level_name = normalize_string(row.get("level"))
        if not level_name:
            continue

        key = (level_name, dataset_id)
        if key in seen:
            continue
        seen.add(key)

        exists = (
            db.query(Level)
            .filter(Level.level == level_name, Level.dataset_id == dataset_id)
            .first()
        )
        if exists:
            continue

        db.add(Level(
            level=level_name,
            total_num=int(row["total_num"]) if row.get("total_num") else None,
            active_days_mask=row.get("active_days_mask"),
            dataset_id=dataset_id
        ))

    db.commit()
