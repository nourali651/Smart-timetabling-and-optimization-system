from __future__ import annotations

from typing import List, Dict, Iterable, Optional

from .models import (
    TimeSlot,
    ScheduleRow,
    AllocationFailure,
    AllocationResult,
    LectureSession,
    CANONICAL_DAYS_ORDER,
)
from .occupancy import OccupancyMap
from .constraints import (
    can_schedule_lecture,
    can_schedule_section,
    normalize_room_type,
    normalize_day,
)


class GreedyAllocator:
    def __init__(
        self,
        *,
        dataset_id: int,
        user_id: int,
        periods,  # list[Period ORM]
        ctx,
         
        days_order: Optional[List[str]] = None,
        lectures_first: bool = True,
        logger=None,
    ):
        self.dataset_id = dataset_id
        self.user_id = user_id
        self.periods = periods
        self.ctx = ctx
        self.days_order = days_order
        self.lectures_first = lectures_first
        self.log = logger

        # rooms grouped by normalized type
        self.rooms_by_type: Dict[str, List[int]] = {}
        for room_id, kind in (ctx.room_types or {}).items():
            rk = normalize_room_type(kind)
            self.rooms_by_type.setdefault(rk, []).append(int(room_id))

    # =========================
    # SLOT GENERATOR
    # =========================
    def _iter_slots(self) -> Iterable[TimeSlot]:
        """
        Generate candidate slots from the actual Period rows.

        IMPORTANT:
        Periods in DB are day-specific (Period.day_of_week + times).
        We must not combine "all days" with "all times" or we can produce
        slots that do not exist in the dataset (and can lead to day rule
        violations / mismatched periods).
        """
        # group periods by normalized day
        periods_by_day: Dict[str, list] = {}
        for p in self.periods:
            d = normalize_day(getattr(p, "day_of_week", ""))
            periods_by_day.setdefault(d, []).append(p)

        # keep deterministic ordering within a day
        for d, plist in periods_by_day.items():
            plist.sort(key=lambda x: (x.start_time, x.end_time))

        # iterate days in desired order (fallback to canonical)
        days = [normalize_day(d) for d in (self.days_order or CANONICAL_DAYS_ORDER)]
        for day in days:
            for period in periods_by_day.get(day, []):
                yield (day, period.start_time, period.end_time)

    # =========================
    # FAILURE HELPERS
    # =========================
    def _fail(self, session, *, session_type: str, reason: str) -> AllocationFailure:
        return AllocationFailure(
            session_type=session_type,
            course_id=int(getattr(session, "course_id")),
            level_id=int(getattr(session, "level_id")),
            track=getattr(session, "track", None),
            doctor_id=getattr(session, "doctor_id", None),
            assistant_id=getattr(session, "assistant_id", None),
            subgroup_id=getattr(session, "subgroup_id", None),
            reason=reason,
        )

    # =========================
    # MULTI-TRACK EXPANSION (DEFENSIVE SAFETY NET)
    # =========================
    def _expand_lectures(self, lectures) -> List[LectureSession]:
        """
        Defensive expansion of any LectureSession whose track is still a
        composite string like "ai,cyber".  The extractor should have already
        expanded these, but this method guards against any call path that
        bypasses the extractor.

        Single-track and non-track sessions pass through unchanged.
        group_id is always None for track-based sessions (mutual exclusion
        enforced by reserve_lecture).
        """
        expanded: List[LectureSession] = []
        for session in lectures:
            raw_track = getattr(session, "track", None)
            if raw_track and "," in str(raw_track):
                # Composite track — split into one session per track
                tracks = [t.strip() for t in str(raw_track).split(",") if t.strip()]
                for single_track in tracks:
                    expanded.append(
                        LectureSession(
                            course_id=session.course_id,
                            level_id=session.level_id,
                            doctor_id=session.doctor_id,
                            required_room_type=session.required_room_type,
                            group_id=None,         # track-based: never set group_id
                            track=single_track,
                        )
                    )
            else:
                expanded.append(session)
        return expanded

    # =========================
    # MAIN ALLOCATOR
    # =========================
    def allocate(self, lectures, sections) -> AllocationResult:
        # Defensive expansion in case any composite track slips through extractor
        lectures = self._expand_lectures(list(lectures))
        occupancy = OccupancyMap()
        rows: List[ScheduleRow] = []
        failures: List[AllocationFailure] = []

        # ==========================================
        # Lecture priority (SAFE – ordering only)
        # ==========================================
        def lecture_priority(session):
            mask = self.ctx.level_active_days.get(session.level_id, "")
            return mask.count("1")
        

        def section_priority(session):
            mask = self.ctx.level_active_days.get(session.level_id, "")
            return mask.count("1")



        def alloc_one(session, *, is_lecture: bool):
            session_type = "lecture" if is_lecture else "section"

            # -----------------------------
            # Defensive validation
            # -----------------------------
            if is_lecture:
                if session.doctor_id is None:
                    failures.append(
                        self._fail(session, session_type=session_type, reason="NO_DOCTOR")
                    )
                    return
            else:
                if session.subgroup_id is None or session.subgroup_id < 0:
                    failures.append(
                        self._fail(
                            session,
                            session_type=session_type,
                            reason="SUBGROUP_NOT_FOUND",
                        )
                    )
                    return

            required = normalize_room_type(getattr(session, "required_room_type", ""))
            rooms = self.rooms_by_type.get(required, [])

            if not rooms:
                failures.append(
                    self._fail(
                        session,
                        session_type=session_type,
                        reason="NO_ROOMS_FOR_TYPE",
                    )
                )
                return

            # -----------------------------
            # Try all slots
            # -----------------------------
            for slot in self._iter_slots():
                for room_id in rooms:

                    ok = (
                        can_schedule_lecture(
                            session=session,
                            slot=slot,
                            room_id=room_id,
                            occupancy=occupancy,
                            ctx=self.ctx,
                        )
                        if is_lecture
                        else can_schedule_section(
                            session=session,
                            slot=slot,
                            room_id=room_id,
                            occupancy=occupancy,
                            ctx=self.ctx,
                        )
                    )

                    if not ok:
                        continue

                    day, start_time, end_time = slot

                    # =========================
                    # LECTURE
                    # =========================
                    if is_lecture:
                        # ✅ FINAL DEFENSIVE CHECK
                        if (
                            (session.group_id is None and session.track is None)
                            or (session.group_id is not None and session.track is not None)
                        ):
                            failures.append(
                                self._fail(
                                    session,
                                    session_type="lecture",
                                    reason="INVALID_AUDIENCE",
                                )
                            )
                            return

                        occupancy.reserve_lecture(
                            doctor_id=session.doctor_id,
                            room_id=room_id,
                            course_id=session.course_id,
                            slot=slot,
                            group_id=session.group_id,
                            track=session.track,
                        )

                        # At this point can_schedule_lecture has already ensured
                        # that all audience subgroups (group or track) are free,
                        # so we atomically reserve them all without per-subgroup
                        # failure logging.
                        if session.group_id is not None:
                            for subgroup_id in self.ctx.group_to_subgroups.get(
                                session.group_id, []
                            ):
                                occupancy.reserve_subgroup(subgroup_id, slot)
                        elif session.track is not None:
                            for subgroup_id in self.ctx.track_to_subgroups.get(
                                session.track, []
                            ):
                                occupancy.reserve_subgroup(subgroup_id, slot)

                        rows.append(
                            ScheduleRow(
                                dataset_id=self.dataset_id,
                                user_id=self.user_id,
                                session_type="lecture",
                                course_id=session.course_id,
                                level_id=session.level_id,
                                track=session.track,
                                group_id=session.group_id,
                                day=day,
                                start_time=start_time,
                                end_time=end_time,
                                room_id=room_id,
                                doctor_id=session.doctor_id,
                            )
                        )

                    # =========================
                    # SECTION
                    # =========================
                    else:
                        occupancy.reserve_section(
                            assistant_id=session.assistant_id,
                            room_id=room_id,
                            slot=slot,
                            subgroup_id=session.subgroup_id,
                            track=session.track, 
                        )

                        rows.append(
                            ScheduleRow(
                                dataset_id=self.dataset_id,
                                user_id=self.user_id,
                                session_type="section",
                                course_id=session.course_id,
                                level_id=session.level_id,
                                track=session.track,
                                day=day,
                                start_time=start_time,
                                end_time=end_time,
                                room_id=room_id,
                                assistant_id=session.assistant_id,
                                subgroup_id=session.subgroup_id,
                            )
                        )

                    return

            failures.append(
                self._fail(session, session_type=session_type, reason="NO_VALID_SLOT")
            )

        # =========================
        # RUN ORDER
        # =========================
        if self.lectures_first:
            lectures = sorted(lectures, key=lecture_priority)
            sections = sorted(sections, key=section_priority)


            for s in lectures:
                alloc_one(s, is_lecture=True)
            for s in sections:
                alloc_one(s, is_lecture=False)
        else:
            for s in sections:
                alloc_one(s, is_lecture=False)
            for s in lectures:
                alloc_one(s, is_lecture=True)

        return AllocationResult(rows=rows, failures=failures)
