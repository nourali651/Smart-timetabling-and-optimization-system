import random
import math
from typing import List, Dict, Set
from collections import defaultdict

from sqlalchemy.orm import Session

from app.models.schedule import Schedule
from app.models.periods import Period
from app.models.rooms import Room
from app.models.staff_availability import StaffAvailability
from app.models.levels import Level
from app.models.subgroups import Subgroup
from app.models.timetables import Timetable
from app.models.courses import Course

from app.services.scheduler.occupancy import OccupancyMap
from app.services.scheduler.constraints import (
    can_schedule_lecture,
    can_schedule_section,
    ConstraintContext,
    normalize_room_type
)


class TimetableOptimizer:

    def __init__(self, db: Session, dataset_id: int, mode: str = "balanced"):

        self.db = db
        self.dataset_id = dataset_id
        self.mode = mode

        base_timetable = (
            db.query(Timetable)
            .filter(
                Timetable.dataset_id == dataset_id,
                Timetable.version == 1
            )
            .first()
        )

        if not base_timetable:
            raise RuntimeError("Generated timetable (version 1) not found")

        last_version = (
            db.query(Timetable.version)
            .filter(Timetable.dataset_id == dataset_id)
            .order_by(Timetable.version.desc())
            .first()
        )

        new_version = (last_version[0] if last_version else 1) + 1

        new_timetable = Timetable(
            dataset_id=dataset_id,
            version=new_version,
            is_optimized=True,
            optimization_goal=mode
        )

        db.add(new_timetable)
        db.commit()
        db.refresh(new_timetable)

        base_rows = (
            db.query(Schedule)
            .filter(Schedule.timetable_id == base_timetable.id)
            .all()
        )

        new_rows = []

        for r in base_rows:

            new_row = Schedule(
                timetable_id=new_timetable.id,
                dataset_id=r.dataset_id,
                course_id=r.course_id,
                doctor_id=r.doctor_id,
                assistant_id=r.assistant_id,
                room_id=r.room_id,
                period_id=r.period_id,
                group_id=r.group_id,
                subgroup_id=r.subgroup_id,
                track=r.track,
            )

            db.add(new_row)
            new_rows.append(new_row)

        db.commit()

        self.rows: List[Schedule] = new_rows

        # ---------------- Periods ----------------

        self.periods: List[Period] = (
            db.query(Period)
            .filter(Period.dataset_id == dataset_id)
            .all()
        )

        self.period_map: Dict[int, Period] = {p.id: p for p in self.periods}

        # ---------------- Rooms ----------------

        self.rooms: List[Room] = (
            db.query(Room)
            .filter(Room.dataset_id == dataset_id)
            .all()
        )

        self.rooms_by_type = defaultdict(list)

        for r in self.rooms:
            rtype = normalize_room_type(r.kind)
            self.rooms_by_type[rtype].append(r)

        # ---------------- Staff availability ----------------

        staff_rows = (
            db.query(StaffAvailability)
            .filter(StaffAvailability.dataset_id == dataset_id)
            .all()
        )

        self.doctor_available_days: Dict[int, Set[str]] = defaultdict(set)

        for row in staff_rows:
            self.doctor_available_days[row.staff_id].add(row.day_of_week.lower())

        # ---------------- Courses ----------------

        courses = (
            db.query(Course)
            .filter(Course.dataset_id == dataset_id)
            .all()
        )

        self.course_room_type = {
            c.id: normalize_room_type(getattr(c, "required_room_type", None) or "class")
            for c in courses
        }

        self.course_level = {
            c.id: c.level_id
            for c in courses
        }

        # ---------------- Occupancy ----------------

        self.occupancy = OccupancyMap()
        self._initialize_occupancy()

        # ---------------- Constraint context ----------------

        levels = (
            db.query(Level)
            .filter(Level.dataset_id == dataset_id)
            .all()
        )

        level_active_days = {
            lvl.id: lvl.active_days_mask
            for lvl in levels
        }

        room_types = {
            r.id: r.kind
            for r in self.rooms
        }

        subgroups = (
            db.query(Subgroup)
            .filter(Subgroup.dataset_id == dataset_id)
            .all()
        )

        subgroup_to_group = {
            sg.id: sg.group_id
            for sg in subgroups
        }

        self.ctx = ConstraintContext(
            level_active_days=level_active_days,
            doctor_availability={},
            assistant_availability={},
            room_types=room_types,
            subgroup_to_group=subgroup_to_group,
            subgroups=subgroups
        )

    # ------------------------------------------------

    def _initialize_occupancy(self):

        for row in self.rows:

            period = self.period_map.get(row.period_id)
            if not period:
                continue

            slot = (period.day_of_week, period.start_time, period.end_time)

            if row.doctor_id:

                self.occupancy.reserve_lecture(
                    doctor_id=row.doctor_id,
                    room_id=row.room_id,
                    course_id=row.course_id,
                    slot=slot,
                    group_id=row.group_id,
                    track=row.track,
                )

            else:

                self.occupancy.reserve_section(
                    assistant_id=row.assistant_id,
                    room_id=row.room_id,
                    slot=slot,
                    subgroup_id=row.subgroup_id,
                    track=row.track,
                )

    def _rebuild_occupancy(self):
        self.occupancy = OccupancyMap()
        self._initialize_occupancy()

    # ------------------------------------------------

    def optimize(self, iterations: int = 20000):

        temperature = 1000
        cooling_rate = 0.999

        current_score = self.score()

        best_score = current_score
        best_periods = [r.period_id for r in self.rows]
        best_rooms = [r.room_id for r in self.rows]

        for _ in range(iterations):

            if random.random() < 0.7:
                improved = self._try_move(current_score, temperature)
            else:
                improved = self._try_swap(current_score, temperature)

            if improved is not None:
                current_score = improved

                if current_score < best_score:
                    best_score = current_score
                    best_periods = [r.period_id for r in self.rows]
                    best_rooms = [r.room_id for r in self.rows]

            temperature *= cooling_rate

        for i, row in enumerate(self.rows):
            row.period_id = best_periods[i]
            row.room_id = best_rooms[i]

        self._rebuild_occupancy()
        self.db.commit()

        return self.rows

    # ------------------------------------------------

    def _try_move(self, current_score, temperature):

        # prefer lectures to affect staff workload
        if random.random() < 0.6:
            lectures = [r for r in self.rows if r.doctor_id]
            row = random.choice(lectures) if lectures else random.choice(self.rows)
        else:
            row = random.choice(self.rows)

        current_period = self.period_map[row.period_id]

        # 50% chance to change the DAY
        if random.random() < 0.5:
            other_days = [
                p for p in self.periods
                if p.day_of_week != current_period.day_of_week
            ]
            period = random.choice(other_days) if other_days else random.choice(self.periods)
        else:
            period = random.choice(self.periods)

        required_type = self.course_room_type.get(row.course_id)
        possible_rooms = self.rooms_by_type.get(required_type) or self.rooms
        room = random.choice(possible_rooms)

        if not self._is_valid_move(row, period, room):
            return None

        old_period = row.period_id
        old_room = row.room_id

        row.period_id = period.id
        row.room_id = room.id

        new_score = self.score()

        if new_score < current_score:
            self._rebuild_occupancy()
            return new_score

        probability = math.exp(-(new_score - current_score) / temperature)

        if random.random() < probability:
            self._rebuild_occupancy()
            return new_score

        row.period_id = old_period
        row.room_id = old_room

        return None

    # ------------------------------------------------

    def _try_swap(self, current_score, temperature):

        row1, row2 = random.sample(self.rows, 2)

        p1 = self.period_map.get(row1.period_id)
        p2 = self.period_map.get(row2.period_id)

        r1 = next((r for r in self.rooms if r.id == row1.room_id), None)
        r2 = next((r for r in self.rooms if r.id == row2.room_id), None)

        if not p1 or not p2 or not r1 or not r2:
            return None

        if not self._is_valid_move(row1, p2, r2):
            return None

        if not self._is_valid_move(row2, p1, r1):
            return None

        old_p1, old_r1 = row1.period_id, row1.room_id
        old_p2, old_r2 = row2.period_id, row2.room_id

        row1.period_id, row2.period_id = old_p2, old_p1
        row1.room_id, row2.room_id = old_r2, old_r1

        new_score = self.score()

        if new_score < current_score:
            self._rebuild_occupancy()
            return new_score

        probability = math.exp(-(new_score - current_score) / temperature)

        if random.random() < probability:
            self._rebuild_occupancy()
            return new_score

        row1.period_id, row2.period_id = old_p1, old_p2
        row1.room_id, row2.room_id = old_r1, old_r2

        return None
    
    def _is_valid_move(self, row, period, room):

        slot = (period.day_of_week, period.start_time, period.end_time)

        if row.doctor_id:

            class Session: pass

            session = Session()
            session.doctor_id = row.doctor_id
            session.level_id = self.course_level.get(row.course_id)
            session.group_id = row.group_id
            session.track = row.track
            session.required_room_type = self.course_room_type.get(row.course_id)

            return can_schedule_lecture(
                session=session,
                slot=slot,
                room_id=room.id,
                occupancy=self.occupancy,
                ctx=self.ctx,
            )

        else:

            class Session: pass

            session = Session()
            session.subgroup_id = row.subgroup_id
            session.assistant_id = row.assistant_id
            session.level_id = self.course_level.get(row.course_id)
            session.track = row.track
            session.required_room_type = self.course_room_type.get(row.course_id)

            return can_schedule_section(
                session=session,
                slot=slot,
                room_id=room.id,
                occupancy=self.occupancy,
                ctx=self.ctx,
            )

    # ------------------------------------------------

    def score(self):

        gaps = self.student_gap_penalty()
        staff = self.staff_balance_penalty()

        gaps_norm = gaps / (len(self.rows) * 2 + 1)
        staff_norm = staff / (len(self.rows) * 3 + 1)

        if self.mode == "reduce_gaps":
            return 0.8 * gaps_norm + 0.2 * staff_norm

        if self.mode == "balance_staff":
            return 0.1 * gaps_norm + 0.9 * staff_norm

        return 0.5 * gaps_norm + 0.5 * staff_norm

    # ------------------------------------------------

    def student_gap_penalty(self):
        penalty = 0
        student_day_periods = defaultdict(lambda: defaultdict(list))

        for row in self.rows:

            period = self.period_map.get(row.period_id)
            if not period:
                continue

            day = period.day_of_week
            pid = period.id

            # Track-based students
            if row.track and row.subgroup_id:
                student_id = f"{row.track}_{row.subgroup_id}"
                student_day_periods[student_id][day].append(pid)

            # Group-based students
            elif row.group_id and row.subgroup_id:
                student_id = f"{row.group_id}_{row.subgroup_id}"
                student_day_periods[student_id][day].append(pid)

            # Lectures affecting full audience
            elif row.group_id:
                for sg in self.ctx.subgroups:
                    if sg.group_id == row.group_id:
                        student_id = f"{row.group_id}_{sg.id}"
                        student_day_periods[student_id][day].append(pid)

            elif row.track:
                for sg in self.ctx.subgroups:
                    if getattr(sg, "track", None) == row.track:
                        student_id = f"{row.track}_{sg.id}"
                        student_day_periods[student_id][day].append(pid)

        for student in student_day_periods:
            for day in student_day_periods[student]:

                periods = sorted(student_day_periods[student][day])

                for i in range(len(periods) - 1):

                    gap = periods[i + 1] - periods[i] - 1

                    if gap > 0:
                        penalty += gap

        return penalty

    # ------------------------------------------------

    def staff_balance_penalty(self):

        penalty = 0

        staff_day_count = defaultdict(lambda: defaultdict(int))

        for row in self.rows:

            period = self.period_map.get(row.period_id)
            if not period:
                continue

            day = period.day_of_week

            # ---------------- DOCTOR ----------------
            if row.doctor_id:

                staff_id = f"doctor_{row.doctor_id}"
                staff_day_count[staff_id][day] += 1

            # ---------------- ASSISTANT ----------------
            elif row.assistant_id:

                staff_id = f"assistant_{row.assistant_id}"
                staff_day_count[staff_id][day] += 1


        for staff_id, day_counts in staff_day_count.items():

            # Doctors have availability rules
            if staff_id.startswith("doctor_"):

                doctor_id = int(staff_id.split("_")[1])
                available_days = self.doctor_available_days.get(doctor_id, set())

                if not available_days:
                    continue

                counts = [day_counts.get(day, 0) for day in available_days]

                # Visiting doctor → compress
                if len(available_days) <= 3:

                    used_days = sum(1 for c in counts if c > 0)
                    penalty += used_days ** 2

                # Full-time doctor → balance
                else:

                    avg = sum(counts) / len(counts)

                    for c in counts:
                        penalty += (c - avg) ** 2

            # Assistants → always balance across used days
            else:

                all_days = [p.day_of_week for p in self.periods]
                unique_days = list(set(all_days))

                counts = [day_counts.get(day, 0) for day in unique_days]

                if not counts:
                    continue

                avg = sum(counts) / len(counts)

                for c in counts:
                    penalty += (c - avg) ** 2

        return penalty

    # ------------------------------------------------
    
    def raw_score(self):

        gaps = self.student_gap_penalty()
        staff = self.staff_balance_penalty()
        return gaps + staff