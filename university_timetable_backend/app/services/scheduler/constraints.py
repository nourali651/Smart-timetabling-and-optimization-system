from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Set

from .models import TimeSlot, day_is_active
from .occupancy import OccupancyMap


# =========================
# NORMALIZATION HELPERS
# =========================

_DAY_ALIASES = {
    "mon": "monday", "monday": "monday",
    "tue": "tuesday", "tues": "tuesday", "tuesday": "tuesday",
    "wed": "wednesday", "weds": "wednesday", "wednesday": "wednesday",
    "thu": "thursday", "thur": "thursday", "thurs": "thursday", "thursday": "thursday",
    "fri": "friday", "friday": "friday",
    "sat": "saturday", "saturday": "saturday",
    "sun": "sunday", "sunday": "sunday",

    # Arabic
    "السبت": "saturday",
    "الأحد": "sunday", "الاحد": "sunday",
    "الإثنين": "monday", "الاثنين": "monday",
    "الثلاثاء": "tuesday",
    "الأربعاء": "wednesday", "الاربعاء": "wednesday",
    "الخميس": "thursday",
    "الجمعة": "friday",
}


_ROOM_TYPE_ALIASES = {
    "hall": {"hall", "lecture_hall", "lecture hall", "amphi", "amphitheatre", "amphitheater", "auditorium"},
    "class": {"class", "classroom", "room", "lecture_room", "lecture room"},
    "lab": {"lab", "laboratory", "computer_lab", "computer lab"},
    "section": {"section", "tutorial", "seminar"},
}


def normalize_day(raw: object) -> str:
    if raw is None:
        return ""
    s = str(raw).strip().lower()
    s = s.replace(".", "").replace(",", "").replace("-", " ").replace("_", " ")
    s = "".join(s.split())
    return _DAY_ALIASES.get(s, s)


def normalize_room_type(raw: object) -> str:
    if raw is None:
        return ""
    s = str(raw).strip().lower().replace("-", " ").replace("_", " ")
    s = " ".join(s.split())

    for canon, variants in _ROOM_TYPE_ALIASES.items():
        if s in variants:
            return canon

    if "lab" in s:
        return "lab"
    if "hall" in s or "amphi" in s:
        return "hall"
    if "section" in s or "tutorial" in s:
        return "section"
    if "class" in s or "room" in s:
        return "class"

    return s


# =========================
# CONSTRAINT CONTEXT
# =========================


@dataclass
class ConstraintContext:
    level_active_days: Dict[int, int]
    doctor_availability: Dict[int, Set[TimeSlot]]
    assistant_availability: Dict[int, Set[TimeSlot]]
    room_types: Dict[int, str]
    subgroup_to_group: Dict[int, int]
    subgroups: List[object]

    # Maps used for audience-conflict resolution.
    # group_id  -> list of subgroup_ids that belong to that group
    # track     -> list of subgroup_ids that belong to that track
    # subgroup  -> the single canonical track string for that subgroup
    # All default to empty so that callers that pre-date these fields don't break.
    group_to_subgroups: Dict[int, List[int]] = None   # type: ignore[assignment]
    track_to_subgroups: Dict[str, List[int]] = None   # type: ignore[assignment]
    subgroup_to_track:  Dict[int, str]       = None   # type: ignore[assignment]

    def __post_init__(self):
        if self.group_to_subgroups is None:
            self.group_to_subgroups = {}
        if self.track_to_subgroups is None:
            self.track_to_subgroups = {}
        if self.subgroup_to_track is None:
            self.subgroup_to_track = {}
# =========================
# LECTURE CONSTRAINTS
# =========================

def can_schedule_lecture(
    *,
    session,
    slot: TimeSlot,
    room_id: int,
    occupancy: OccupancyMap,
    ctx: ConstraintContext,
) -> bool:
    day, _, _ = slot

    # 1️⃣ Doctor
    if session.doctor_id is None:
        return False

    # 2️⃣ Level active day
    mask = ctx.level_active_days.get(session.level_id)
    if mask is None or not day_is_active(mask, day):
        return False

    # 3️⃣ Room type
    if normalize_room_type(ctx.room_types.get(room_id)) != normalize_room_type(
        session.required_room_type
    ):
        return False

    # 4️⃣ Doctor availability
    if not occupancy.is_doctor_free(session.doctor_id, slot):
        return False

    # 5️⃣ Audience collision (group/track) + collect audience subgroups
    subgroup_ids = []
    if session.track is not None:
        if not occupancy.is_track_free(session.track, slot):
            return False
        subgroup_ids = getattr(ctx, "track_to_subgroups", {}).get(session.track, [])
    else:
        if session.group_id is None:
            return False
        if not occupancy.is_group_free(session.group_id, slot):
            return False
        subgroup_ids = getattr(ctx, "group_to_subgroups", {}).get(session.group_id, [])

    # 6️⃣ All audience subgroups must be free
    for subgroup_id in subgroup_ids:
        if not occupancy.is_subgroup_free(subgroup_id, slot):
            return False

    # 7️⃣ Room availability
    if not occupancy.is_room_free(room_id, slot):
        return False

    return True


# =========================
# SECTION CONSTRAINTS
# =========================

def can_schedule_section(
    *,
    session,
    slot: TimeSlot,
    room_id: int,
    occupancy: OccupancyMap,
    ctx: ConstraintContext,
) -> bool:
    day, _, _ = slot



    # 1️⃣ Basic validation
    if session.subgroup_id is None or session.assistant_id is None:
        return False

    # 2️⃣ Level active day
    mask = ctx.level_active_days.get(session.level_id)
    if mask is None or not day_is_active(mask, day):
        return False

    # 3️⃣ Room type (sections NOT allowed in halls)
    room_type = normalize_room_type(ctx.room_types.get(room_id))
    if room_type == "hall":
        return False

    if room_type != normalize_room_type(session.required_room_type):
        return False
    
    # 4️⃣ Assistant free
    if not occupancy.is_assistant_free(session.assistant_id, slot):
        return False

    # 5️⃣ Subgroup free – prevent multiple sessions for same subgroup in slot
    if not occupancy.is_subgroup_free(session.subgroup_id, slot):
        return False

    # 🔥 6️⃣ RULE 1: Prevent section during GROUP lecture
    # If subgroup belongs to a group, block section when that group has a lecture.
    group_id = ctx.subgroup_to_group.get(session.subgroup_id)
    if group_id is not None:
        if not occupancy.is_group_free(group_id, slot):
            return False

    # 🔥 7️⃣ RULE 2: Prevent section during a lecture of the subgroup's OWN track.
    #
    # We derive the subgroup's single canonical track from subgroup_to_track
    # (set by the builder from the subgroup's own track column).
    # session.track is used as fallback for backwards compat, but it may be
    # a composite string like "ai,cyber" for multi-track courses — we must
    # NOT use a composite string here because occupancy is keyed on single
    # tracks only (lectures are now always reserved per single track after
    # the _expand_lectures step in the allocator).
    #
    # Correct logic:
    #   - subgroup belongs to track "ai"  → block only when AI lecture is in slot
    #   - subgroup belongs to track "cyber" → block only when Cyber lecture is in slot
    #   - subgroup has no track            → no track-lecture conflict possible
    raw_track = (
        getattr(ctx, "subgroup_to_track", {}).get(session.subgroup_id)
        or session.track
    )
    # Guard: never pass a composite "ai,cyber" string into occupancy.
    # If somehow a composite leaks through, we conservatively skip the check
    # (it means the caller hasn't expanded lectures yet — don't over-block).
    if raw_track and "," not in str(raw_track):
        if not occupancy.is_track_free(raw_track, slot):
            return False

    # 8️⃣ Room availability
    if not occupancy.is_room_free(room_id, slot):
        return False

    return True
