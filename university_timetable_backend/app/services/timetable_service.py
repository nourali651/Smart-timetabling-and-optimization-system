from sqlalchemy.orm import Session

from app.models.schedule import Schedule
from app.models.timetables import Timetable

from app.services.scheduler.persistence import generate_and_persist_schedule


def generate_timetable_for_dataset(
    db: Session,
    dataset_id: int,
    user_id: int,
    optimization_mode: str = "balanced",
):

    # ------------------------------------------------
    # Remove previous timetables for this dataset
    # ------------------------------------------------

    old_timetables = (
        db.query(Timetable)
        .filter(Timetable.dataset_id == dataset_id)
        .all()
    )

    for t in old_timetables:
        db.query(Schedule).filter(
            Schedule.timetable_id == t.id
        ).delete()

    db.query(Timetable).filter(
        Timetable.dataset_id == dataset_id
    ).delete()

    db.commit()

    # ------------------------------------------------
    # Create new timetable version = 1
    # ------------------------------------------------

    timetable = Timetable(
        dataset_id=dataset_id,
        version=1,
        is_optimized=False,
        optimization_goal=None,
    )

    db.add(timetable)
    db.commit()
    db.refresh(timetable)

    # ------------------------------------------------
    # Generate schedule rows
    # ------------------------------------------------

    result, rule_conflicts = generate_and_persist_schedule(
        db=db,
        dataset_id=dataset_id,
        user_id=user_id,
    )

    # ------------------------------------------------
    # Attach schedule rows to timetable version
    # ------------------------------------------------

    db.query(Schedule).filter(
        Schedule.dataset_id == dataset_id
    ).update(
        {"timetable_id": timetable.id}
    )

    db.commit()

    return result