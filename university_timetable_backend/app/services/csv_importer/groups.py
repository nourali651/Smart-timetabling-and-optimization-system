from sqlalchemy.orm import Session
from app.models.groups import Group
from app.models.levels import Level
from app.services.csv_importer.common import normalize_string


def import_groups_csv(*, reader, db: Session, dataset_id: int):
    seen = set()

    for row in reader:
        group_name = normalize_string(row.get("group_name"))
        level_name = normalize_string(row.get("level"))
        group_type = normalize_string(row.get("type"))

        if not group_name or not level_name or not group_type:
            continue

        if group_type not in ["group", "track"]:
            raise ValueError(f"Invalid group type: {group_type}")

        level = db.query(Level).filter(
            Level.level == level_name,
            Level.dataset_id == dataset_id
        ).first()
        if not level:
            continue

        key = (group_name, level.id)
        if key in seen:
            continue
        seen.add(key)

        exists = db.query(Group).filter(
            Group.group_name == group_name,
            Group.level_id == level.id,
            Group.dataset_id == dataset_id
        ).first()
        if exists:
            continue

        db.add(Group(
            group_name=group_name,
            level_id=level.id,
            size=int(row["size"]) if row.get("size") else None,
            type=group_type,          # ✅ FIX IS HERE
            dataset_id=dataset_id
        ))

    db.commit()
