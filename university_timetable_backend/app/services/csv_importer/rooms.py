from sqlalchemy.orm import Session
from app.models.rooms import Room
from app.services.csv_importer.common import normalize_string


def import_rooms_csv(*, reader, db: Session, dataset_id: int):
    seen = set()

    for row in reader:
        name = normalize_string(row.get("name"))
        kind = normalize_string(row.get("kind"))

        if not name:
            continue

        key = (name, kind, dataset_id)
        if key in seen:
            continue
        seen.add(key)

        exists = db.query(Room).filter(
            Room.name == name,
            Room.kind == kind,
            Room.dataset_id == dataset_id
        ).first()
        if exists:
            continue

        db.add(Room(
            room_id=row.get("room_id"),
            name=name,
            kind=kind,
            dataset_id=dataset_id
        ))

    db.commit()
