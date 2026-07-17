# Conflict detection for generated timetables
# app/services/scheduler/validation.py

from collections import defaultdict
from typing import Dict, List, Tuple

from app.services.scheduler.models import ScheduleRow
from app.services.scheduler.models import day_is_active
from app.services.scheduler.constraints import normalize_day

Key = Tuple[object, str, object, object]  # (id, day, start, end)


# =========================
# RULE 1 & 2: Lecture vs Section overlap
# =========================


def _slot_key(day: str, start: object, end: object) -> Tuple[str, object, object]:
    return (str(day).lower(), start, end)


def find_lecture_section_group_conflicts(
    rows: List[ScheduleRow],
    subgroup_to_group: Dict[int, int],
    group_to_subgroups: Dict[int, List[int]],
) -> List[Tuple[ScheduleRow, ScheduleRow]]:
    """
    RULE 1: Group lecture overlapping with section for a subgroup of that group.
    Returns list of (lecture_row, section_row) conflicts.
    """
    conflicts: List[Tuple[ScheduleRow, ScheduleRow]] = []
    lectures_by_slot: Dict[Tuple[str, object, object], List[ScheduleRow]] = defaultdict(list)
    sections_by_slot: Dict[Tuple[str, object, object], List[ScheduleRow]] = defaultdict(list)

    for r in rows:
        key = _slot_key(r.day, r.start_time, r.end_time)
        if r.session_type == "lecture" and r.group_id is not None:
            lectures_by_slot[key].append(r)
        elif r.session_type == "section" and r.subgroup_id is not None:
            sections_by_slot[key].append(r)

    for slot, lectures in lectures_by_slot.items():
        sections = sections_by_slot.get(slot, [])
        group_ids = {lec.group_id for lec in lectures}
        subgroup_ids_in_lecture_groups = set()
        for gid in group_ids:
            subgroup_ids_in_lecture_groups.update(group_to_subgroups.get(gid, []))

        for sec in sections:
            group_id = subgroup_to_group.get(sec.subgroup_id)
            if group_id is not None and sec.subgroup_id in subgroup_ids_in_lecture_groups:
                for lec in lectures:
                    if lec.group_id == group_id:
                        conflicts.append((lec, sec))
                        break

    return conflicts


def find_lecture_section_track_conflicts(
    rows: List[ScheduleRow],
    subgroup_to_track: Dict[int, str],
    track_to_subgroups: Dict[str, List[int]],
) -> List[Tuple[ScheduleRow, ScheduleRow]]:
    """
    RULE 2: Track lecture overlapping with section for a subgroup of that track.
    Returns list of (lecture_row, section_row) conflicts.
    """
    conflicts: List[Tuple[ScheduleRow, ScheduleRow]] = []
    lectures_by_slot: Dict[Tuple[str, object, object], List[ScheduleRow]] = defaultdict(list)
    sections_by_slot: Dict[Tuple[str, object, object], List[ScheduleRow]] = defaultdict(list)

    for r in rows:
        key = _slot_key(r.day, r.start_time, r.end_time)
        if r.session_type == "lecture" and r.track is not None:
            lectures_by_slot[key].append(r)
        elif r.session_type == "section" and r.subgroup_id is not None:
            sections_by_slot[key].append(r)

    for slot, lectures in lectures_by_slot.items():
        sections = sections_by_slot.get(slot, [])
        track_subgroups: Dict[str, set] = {}
        for lec in lectures:
            if lec.track:
                track_subgroups.setdefault(lec.track, set()).update(
                    track_to_subgroups.get(lec.track, [])
                )

        for sec in sections:
            track = subgroup_to_track.get(sec.subgroup_id)
            if track is None:
                continue
            for lec in lectures:
                sg_set = track_subgroups.get(lec.track, set())
                if lec.track == track and sec.subgroup_id in sg_set:
                    conflicts.append((lec, sec))
                    break

    return conflicts


def check_lecture_section_rules(
    rows: List[ScheduleRow],
    *,
    subgroup_to_group: Dict[int, int],
    group_to_subgroups: Dict[int, List[int]],
    subgroup_to_track: Dict[int, str],
    track_to_subgroups: Dict[str, List[int]],
) -> Dict[str, List[Tuple[ScheduleRow, ScheduleRow]]]:
    """
    RULE 1 & 2: Detect group/track lecture + section overlap conflicts.
    Returns {"group_violations": [(lec, sec), ...], "track_violations": [(lec, sec), ...]}
    """
    return {
        "group_violations": find_lecture_section_group_conflicts(
            rows, subgroup_to_group, group_to_subgroups
        ),
        "track_violations": find_lecture_section_track_conflicts(
            rows, subgroup_to_track, track_to_subgroups
        ),
    }


# =========================
# Active-days validation
# =========================


def find_active_day_violations(
    rows: List[ScheduleRow],
    *,
    level_active_days: Dict[int, object],
) -> List[ScheduleRow]:
    """
    Returns ScheduleRow entries whose day is NOT active for their level_id.
    Day is normalized before checking.
    """
    bad: List[ScheduleRow] = []
    for r in rows:
        mask = level_active_days.get(r.level_id)
        if mask is None:
            bad.append(r)
            continue
        day = normalize_day(r.day)
        if not day_is_active(mask, day):
            bad.append(r)
    return bad


def _bucket_by(rows: List[ScheduleRow], attr: str) -> Dict[Key, List[ScheduleRow]]:
    buckets: Dict[Key, List[ScheduleRow]] = defaultdict(list)
    for r in rows:
        rid = getattr(r, attr)
        if rid is None:
            continue
        key = (rid, r.day, r.start_time, r.end_time)
        buckets[key].append(r)
    return buckets


def find_subgroup_conflicts(rows: List[ScheduleRow]) -> List[List[ScheduleRow]]:
    """Same subgroup has multiple sessions in the same period."""
    return [v for v in _bucket_by(rows, "subgroup_id").values() if len(v) > 1]


def find_group_conflicts(rows: List[ScheduleRow]) -> List[List[ScheduleRow]]:
    """Same group has multiple sessions in the same period."""
    return [v for v in _bucket_by(rows, "group_id").values() if len(v) > 1]


def find_track_conflicts(rows: List[ScheduleRow]) -> List[List[ScheduleRow]]:
    """Same track has multiple sessions in the same period."""
    buckets: Dict[Key, List[ScheduleRow]] = defaultdict(list)
    for r in rows:
        if r.track is None:
            continue
        key = (r.track, r.day, r.start_time, r.end_time)
        buckets[key].append(r)
    return [v for v in buckets.values() if len(v) > 1]


def find_room_conflicts(rows: List[ScheduleRow]) -> List[List[ScheduleRow]]:
    """Same room has multiple sessions in the same period."""
    return [v for v in _bucket_by(rows, "room_id").values() if len(v) > 1]


def find_doctor_conflicts(rows: List[ScheduleRow]) -> List[List[ScheduleRow]]:
    """Same doctor has multiple sessions in the same period."""
    return [v for v in _bucket_by(rows, "doctor_id").values() if len(v) > 1]


def find_assistant_conflicts(rows: List[ScheduleRow]) -> List[List[ScheduleRow]]:
    """Same assistant has multiple sessions in the same period."""
    return [v for v in _bucket_by(rows, "assistant_id").values() if len(v) > 1]


def check_all_conflicts(rows: List[ScheduleRow]) -> Dict[str, List[List[ScheduleRow]]]:
    """Run all conflict checks and return counts + conflict lists."""
    return {
        "subgroup": find_subgroup_conflicts(rows),
        "group": find_group_conflicts(rows),
        "track": find_track_conflicts(rows),
        "room": find_room_conflicts(rows),
        "doctor": find_doctor_conflicts(rows),
        "assistant": find_assistant_conflicts(rows),
    }
