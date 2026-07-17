# app/services/scheduler/models.py

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, List, Literal, Optional, Tuple
from datetime import time

from typing import Optional

# ======================
# CANONICAL DAYS (USER INPUT)
# ======================

CANONICAL_DAYS_ORDER = [
    "saturday",
    "sunday",
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
]

NUM_DAYS = len(CANONICAL_DAYS_ORDER)  # = 6


# ======================
# DAY NORMALIZATION
# ======================

def get_day_index(day) -> Optional[int]:
    """
    Converts day (string or int) into canonical index:
    saturday -> 0 ... thursday -> 5
    """
    if day is None:
        return None

    if isinstance(day, int):
        return day if 0 <= day < NUM_DAYS else None

    if isinstance(day, str):
        day = day.lower().strip()
        try:
            return CANONICAL_DAYS_ORDER.index(day)
        except ValueError:
            return None

    return None


# ======================
# TIME / DAY TYPES
# ======================

TimeSlot = Tuple[str, time, time]


# ======================
# ENUM-LIKE LITERALS
# ======================

SessionType = Literal["lecture", "section"]


# ======================
# GENERATED OUTPUT ROW
# ======================

@dataclass(frozen=True)
class ScheduleRow:
    dataset_id: int
    user_id: int

    session_type: SessionType

    course_id: int
    level_id: int
    track: Optional[str]

    day: str
    start_time: time
    end_time: time
    room_id: int

    doctor_id: Optional[int] = None
    assistant_id: Optional[int] = None

    # kept optional for DB compatibility
    group_id: Optional[int] = None
    subgroup_id: Optional[int] = None


# ======================
# ALLOCATION RESULT
# ======================

@dataclass(frozen=True)
class AllocationFailure:
    session_type: SessionType
    course_id: int
    level_id: int
    track: Optional[str] = None  # لو هتستخدم track

    doctor_id: Optional[int] = None
    assistant_id: Optional[int] = None
    group_id: Optional[int] = None   # مهم!
    subgroup_id: Optional[int] = None

    reason: str = "NO_VALID_SLOT"



@dataclass
class AllocationResult:
    rows: List[ScheduleRow]
    failures: List[AllocationFailure]


# ======================
# HELPERS
# ======================

def day_is_active(active_days_mask, day) -> bool:
    """
    Mask can be int or str like '011100'
    """
    day_index = get_day_index(day)
    if day_index is None:
        return False

    # لو mask جاي كـ str زي "011100"، حوّله لـ int
    if isinstance(active_days_mask, str):
        try:
            active_days_mask = int(active_days_mask, 2)  # from binary string to int
        except ValueError:
            return False

    bit_index = (NUM_DAYS - 1) - day_index
    return ((active_days_mask >> bit_index) & 1) == 1



# ======================
# SESSION MODELS (IN-MEMORY)
# ======================



@dataclass(frozen=True)
class LectureSession:
    course_id: int
    level_id: int
    doctor_id: int
    required_room_type: str

    group_id: Optional[int] = None   # ✅ جديد
    track: Optional[str] = None

    


@dataclass(frozen=True)
class SectionSession:
    course_id: int
    level_id: int
    assistant_id: int
    subgroup_id: Optional[int]  # optional
    required_room_type: str
    track: Optional[str] = None



# ======================
# SLOT GENERATOR
# ======================

def iter_all_slots(
    days: Iterable[str],
    periods: Iterable,
) -> Iterable[TimeSlot]:
    for day in days:
        for period in periods:
            yield (day, period.start_time, period.end_time)
