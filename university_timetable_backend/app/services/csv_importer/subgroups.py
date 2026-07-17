from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.subgroups import Subgroup
from app.models.groups import Group
from app.services.csv_importer.common import (
    normalize_string,
    normalize_tracks,
)


def import_subgroups_csv(*, reader, db: Session, dataset_id: int):
    for row in reader:
        # ---- BASIC FIELDS ----
        subgroup_name = normalize_string(row.get("subgroup_name"))
        raw_group_name = row.get("group_name")
        group_name = normalize_string(raw_group_name)

        if not subgroup_name or not group_name:
            continue

        # ---- TRACK (same behavior as doctors) ----
        raw_track = row.get("track")
        tracks = normalize_tracks(raw_track)

        if tracks:
            track_value = ",".join(tracks)
        else:
            track_value = normalize_string(raw_track)

        # ---- RESOLVE GROUP (CASE + SPACE SAFE) ----
        group = (
            db.query(Group)
            .filter(
                func.trim(func.lower(Group.group_name)) == group_name,
                Group.dataset_id == dataset_id,
            )
            .first()
        )

        if not group:
            print(
                f"[SUBGROUP SKIPPED] group not found | "
                f"CSV='{raw_group_name}' normalized='{group_name}'"
            )
            continue

        size_value = int(row["size"]) if row.get("size") else None

        # ---- UPSERT LOGIC ----
        exists = (
            db.query(Subgroup)
            .filter(
                Subgroup.subgroup_name == subgroup_name,
                Subgroup.group_id == group.id,
                Subgroup.dataset_id == dataset_id,
            )
            .first()
        )

        if exists:
            exists.size = size_value
            exists.track = track_value
            continue

        db.add(
            Subgroup(
                subgroup_name=subgroup_name,
                group_id=group.id,
                level_id=group.level_id,
                size=size_value,
                track=track_value,
                dataset_id=dataset_id,
            )
        )

    db.commit()
