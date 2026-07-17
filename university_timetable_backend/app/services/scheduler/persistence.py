from collections import defaultdict
from typing import Dict, List, Set, Tuple

from sqlalchemy.orm import Session

from app.models.levels import Level
from app.models.periods import Period
from app.models.rooms import Room
from app.models.staff_availability import StaffAvailability
from app.models.schedule import Schedule

from app.models.courses import Course
from app.models.doctors import Doctor
from app.models.assistant_lecturers import AssistantLecturer
from app.models.groups import Group
from app.models.subgroups import Subgroup

from app.services.scheduler.extractor import extract_sessions
from app.services.scheduler.allocator import GreedyAllocator
from app.services.scheduler.constraints import ConstraintContext
from app.services.scheduler.models import TimeSlot, AllocationResult
from app.services.scheduler.validation import check_lecture_section_rules


def _load_level_active_days(db: Session, dataset_id: int) -> Dict[int, int]:
    return {
        lvl.id: lvl.active_days_mask
        for lvl in db.query(Level)
        .filter(Level.dataset_id == dataset_id)
        .all()
    }


def _load_room_types(db: Session, dataset_id: int) -> Dict[int, str]:
    return {
        room.id: room.kind
        for room in db.query(Room)
        .filter(Room.dataset_id == dataset_id)
        .all()
    }


def _load_staff_availability(
    db: Session,
    dataset_id: int,
) -> Tuple[Dict[int, Set[TimeSlot]], Dict[int, Set[TimeSlot]]]:

    doctor_availability: Dict[int, Set[TimeSlot]] = defaultdict(set)
    assistant_availability: Dict[int, Set[TimeSlot]] = defaultdict(set)

    staff_rows = (
        db.query(StaffAvailability)
        .filter(StaffAvailability.dataset_id == dataset_id)
        .all()
    )

    periods = (
        db.query(Period)
        .filter(Period.dataset_id == dataset_id)
        .all()
    )

    periods_by_day: Dict[str, List[Period]] = defaultdict(list)
    for p in periods:
        periods_by_day[p.day_of_week.lower()].append(p)

    for row in staff_rows:
        day = row.day_of_week.lower()
        if day not in periods_by_day:
            continue

        for period in periods_by_day[day]:
            slot: TimeSlot = (day, period.start_time, period.end_time)

            if row.staff_name == "doctor":
                doctor_availability[row.staff_id].add(slot)
            elif row.staff_name == "assistant":
                assistant_availability[row.staff_id].add(slot)

    return doctor_availability, assistant_availability


def generate_and_persist_schedule(
    *,
    db: Session,
    dataset_id: int,
    user_id: int,
) -> tuple[AllocationResult, dict]:

    lectures_rows = (
        db.query(Doctor)
        .join(Course, Doctor.course_id == Course.id)
        .filter(Course.dataset_id == dataset_id)
        .all()
    )

    sections_rows = (
        db.query(AssistantLecturer)
        .join(Course, AssistantLecturer.course_id == Course.id)
        .filter(Course.dataset_id == dataset_id)
        .all()
    )

    groups_rows = (
        db.query(Group)
        .filter(Group.dataset_id == dataset_id)
        .all()
    )

    subgroups_rows = (
        db.query(Subgroup)
        .filter(Subgroup.dataset_id == dataset_id)
        .all()
    )

    courses_rows = (
        db.query(Course)
        .filter(Course.dataset_id == dataset_id)
        .all()
    )

    subgroup_to_group = {sg.id: sg.group_id for sg in subgroups_rows}

    lectures, sections = extract_sessions(
        lectures_rows=lectures_rows,
        sections_rows=sections_rows,
        groups_rows=groups_rows,
        subgroups_rows=subgroups_rows,
        courses_rows=courses_rows,
        logger=None,
    )

    periods = (
        db.query(Period)
        .filter(Period.dataset_id == dataset_id)
        .order_by(Period.day_of_week, Period.start_time)
        .all()
    )

    if not periods:
        raise RuntimeError("No periods defined for this dataset")

    doctor_av, assistant_av = _load_staff_availability(db, dataset_id)

    ctx = ConstraintContext(
        level_active_days=_load_level_active_days(db, dataset_id),
        doctor_availability=doctor_av,
        assistant_availability=assistant_av,
        room_types=_load_room_types(db, dataset_id),
        subgroup_to_group=subgroup_to_group,
        subgroups=subgroups_rows
    )

    allocator = GreedyAllocator(
        dataset_id=dataset_id,
        user_id=user_id,
        periods=periods,
        ctx=ctx,
    )

    ctx.group_to_subgroups = {}
    ctx.track_to_subgroups = {}
    ctx.subgroup_to_track = {}

    for sg in ctx.subgroups:
        if sg.group_id is not None:
            ctx.group_to_subgroups.setdefault(sg.group_id, []).append(sg.id)
        if getattr(sg, "track", None):
            ctx.track_to_subgroups.setdefault(sg.track, []).append(sg.id)
            ctx.subgroup_to_track[sg.id] = sg.track

    result = allocator.allocate(lectures=lectures, sections=sections)

    allocated_keys = {
        (r.course_id, r.level_id, r.group_id, r.track)
        for r in result.rows
        if r.session_type == "lecture"
    }

    missing = []
    for lec in lectures:
        key = (lec.course_id, lec.level_id, lec.group_id, lec.track)
        if key not in allocated_keys:
            missing.append(key)

    print("🚨 MISSING LECTURES:", len(missing))

    db.query(Schedule).filter(Schedule.dataset_id == dataset_id).delete(
        synchronize_session=False
    )

    schedules: List[Schedule] = []

    for row in result.rows:

        period = (
            db.query(Period)
            .filter(
                Period.dataset_id == row.dataset_id,
                Period.day_of_week == row.day,
                Period.start_time == row.start_time,
                Period.end_time == row.end_time,
            )
            .first()
        )

        if not period:
            raise RuntimeError(f"No matching period for row {row}")

        if row.session_type == "lecture":
            schedules.append(
                Schedule(
                    dataset_id=row.dataset_id,
                    course_id=row.course_id,
                    doctor_id=row.doctor_id,
                    assistant_id=None,
                    room_id=row.room_id,
                    period_id=period.id,
                    group_id=row.group_id,
                    track=row.track,
                    subgroup_id=None,
                )
            )
        else:
            section_track = None

            if row.subgroup_id is not None:
                section_track = ctx.subgroup_to_track.get(row.subgroup_id)

            if row.subgroup_id is not None and not section_track:
                section_track = row.track

            schedules.append(
                Schedule(
                    dataset_id=row.dataset_id,
                    course_id=row.course_id,
                    doctor_id=None,
                    assistant_id=row.assistant_id,
                    room_id=row.room_id,
                    period_id=period.id,
                    group_id=None,
                    subgroup_id=row.subgroup_id,
                    track=section_track,
                )
            )

    db.add_all(schedules)
    db.commit()

    rule_conflicts = check_lecture_section_rules(
        result.rows,
        subgroup_to_group=ctx.subgroup_to_group,
        group_to_subgroups=ctx.group_to_subgroups,
        subgroup_to_track=ctx.subgroup_to_track,
        track_to_subgroups=ctx.track_to_subgroups,
    )

    return result, rule_conflicts