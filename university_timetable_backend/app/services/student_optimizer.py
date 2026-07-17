from datetime import datetime
import random

from app.models.schedule import Schedule


# =====================================================
# CALCULATE DAYS
# =====================================================

def calculate_days(timetable):

    days = set()

    for session in timetable:
        days.add(session["day"])

    return len(days)


# =====================================================
# CALCULATE GAPS
# =====================================================

def calculate_gaps(timetable):

    total_gap_hours = 0

    timetable = sorted(
        timetable,
        key=lambda session: (
            session["day"],
            session["start_time"]
        )
    )

    for i in range(len(timetable) - 1):

        current_session = timetable[i]
        next_session = timetable[i + 1]

        # Different day
        if current_session["day"] != next_session["day"]:
            continue

        current_end = datetime.strptime(
            current_session["end_time"],
            "%H:%M:%S"
        )

        next_start = datetime.strptime(
            next_session["start_time"],
            "%H:%M:%S"
        )

        gap_hours = (
            next_start - current_end
        ).total_seconds() / 3600

        # Ignore tiny gaps
        if gap_hours >= 1:
            total_gap_hours += gap_hours

    return total_gap_hours


# =====================================================
# CALCULATE LATE LECTURES
# =====================================================

def calculate_late_lectures(timetable):

    late_count = 0

    for session in timetable:

        start_time = session["start_time"]

        hour = int(
            start_time.split(":")[0]
        )

        if hour >= 14:
            late_count += 1

    return late_count


# =====================================================
# CALCULATE FINAL SCORE
# =====================================================

def calculate_score(
    timetable,
    preference
):

    days = calculate_days(timetable)

    gaps = calculate_gaps(timetable)

    late = calculate_late_lectures(
        timetable
    )

    # =====================================
    # MINIMIZE DAYS
    # =====================================

    if preference == "minimize_days":

        score = (
            days * 10000
            + gaps * 100
            + late * 10
        )

        return score

    # =====================================
    # MINIMIZE GAPS
    # =====================================

    elif preference == "minimize_gaps":

        score = (
            gaps * 10000
            + days * 100
            + late * 10
        )

        return score

    # =====================================
    # PREFER MORNING
    # =====================================

    elif preference == "prefer_morning":

        score = (
            late * 10000
            + gaps * 100
            + days * 10
        )

        return score

    return (
        days * 100
        + gaps * 10
        + late * 5
    )


# =====================================================
# CONFLICT DETECTION
# =====================================================

def has_student_conflict(
    timetable,
    new_session
):

    for session in timetable:

        # Different day
        if session["day"] != new_session["day"]:
            continue

        start1 = session["start_time"]
        end1 = session["end_time"]

        start2 = new_session["start_time"]
        end2 = new_session["end_time"]

        # Time overlap
        if start1 < end2 and start2 < end1:
            return True

    return False


# =====================================================
# GROUP CONFLICT
# =====================================================

def group_has_conflict(
    timetable,
    sessions_group
):

    for session in sessions_group:

        if has_student_conflict(
            timetable,
            session
        ):
            return True

    return False


# =====================================================
# GENERATE VALID TIMETABLES
# =====================================================

def generate_valid_timetables(
    courses,
    preference
):
    
    print("START OPTIMIZATION")

    MAX_TIMETABLES = 5000

    valid_timetables = []

    generated_signatures = set()

    # =====================================
    # SORT COURSES
    # Smaller combinations first
    # =====================================

    courses.sort(

        key=lambda course:

            len(course["lecture_groups"]) *
            max(
                1,
                len(course["section_groups"])
            )
    )
    
    print("AFTER SORT")

    # =================================================
    # BACKTRACK
    # =================================================

    def backtrack(
        course_index,
        current_timetable
    ):

        # =====================================
        # STOP IF LIMIT REACHED
        # =====================================

        if len(valid_timetables) >= MAX_TIMETABLES:
            return

        # =====================================
        # BASE CASE
        # =====================================

        if course_index == len(courses):

            sorted_timetable = sorted(
                current_timetable,
                key=lambda session: (
                    session["day"],
                    session["start_time"]
                )
            )


            # =====================================
            # UNIQUE SIGNATURE
            # =====================================

            signature = tuple(sorted(

                (
                    session["course_name"],
                    session["type"],
                    session["day"],
                    session["start_time"],
                    session.get("group"),
                    session.get("subgroup")
                )

                for session in sorted_timetable
            ))

            if signature in generated_signatures:
                return

            generated_signatures.add(
                signature
            )

            score = calculate_score(
                sorted_timetable,
                preference
            )
            
            # course_ids = set(
            #     s["course_id"]
            #     for s in current_timetable
            # )
            
            # if len(course_ids) != len(courses):
            #     return
            
            if len(valid_timetables) == 0:
                from collections import Counter
                print(
                    Counter(
                        s["course_id"]
                        for s in sorted_timetable
                    )
                )

            valid_timetables.append({

                "timetable":
                    sorted_timetable.copy(),

                "score":
                    score,

                "days":
                    calculate_days(
                        sorted_timetable
                    ),

                "gaps":
                    calculate_gaps(
                        sorted_timetable
                    ),

                "late_lectures":
                    calculate_late_lectures(
                        sorted_timetable
                    )
            })

            return

        # =====================================
        # CURRENT COURSE
        # =====================================

        current_course = courses[
            course_index
        ]

        lecture_groups = current_course[
            "lecture_groups"
        ]

        section_groups = current_course[
            "section_groups"
        ]

        # =====================================
        # RANDOMIZE ORDER
        # =====================================

        random.shuffle(lecture_groups)
        random.shuffle(section_groups)

        # =====================================
        # EARLY PRUNING
        # =====================================

        if preference == "minimize_days":

            current_days = calculate_days(
                current_timetable
            )

            if current_days > 5:
                return

        elif preference == "prefer_morning":

            current_late = calculate_late_lectures(
                current_timetable
            )

            if current_late > 4:
                return

        # =================================================
        # CASE 1 → HAS LECTURES
        # =================================================

        if lecture_groups:

            for lecture_group in lecture_groups:

                # Skip conflicts
                if group_has_conflict(
                    current_timetable,
                    lecture_group
                ):
                    continue

                # =====================================
                # ADD LECTURE GROUP
                # =====================================

                current_timetable.extend(
                    lecture_group
                )

                # =====================================
                # HAS SECTIONS
                # =====================================

                if section_groups:

                    for section_group in section_groups:

                        # Skip conflicts
                        if group_has_conflict(
                            current_timetable,
                            section_group
                        ):
                            continue

                        # =====================================
                        # ADD SECTION
                        # =====================================

                        current_timetable.extend(
                            section_group
                        )

                        backtrack(
                            course_index + 1,
                            current_timetable
                        )

                        # Remove section
                        for _ in section_group:
                            current_timetable.pop()

                # =====================================
                # NO SECTIONS
                # =====================================

                else:

                    backtrack(
                        course_index + 1,
                        current_timetable
                    )

                # Remove lecture
                for _ in lecture_group:
                    current_timetable.pop()

        # =================================================
        # CASE 2 → ONLY SECTIONS
        # =================================================

        else:

            for section_group in section_groups:

                # Skip conflicts
                if group_has_conflict(
                    current_timetable,
                    section_group
                ):
                    continue

                current_timetable.extend(
                    section_group
                )

                backtrack(
                    course_index + 1,
                    current_timetable
                )

                for _ in section_group:
                    current_timetable.pop()

    # =====================================
    # START
    # =====================================

    backtrack(0, [])
    print("AFTER BACKTRACK")

    return valid_timetables


# =====================================================
# SORT TIMETABLES
# =====================================================

def sort_timetables_by_score(
    valid_timetables
):

    return sorted(
        valid_timetables,
        key=lambda timetable:
            timetable["score"]
    )


# =====================================================
# GET BEST TIMETABLES
# =====================================================

def get_best_timetables(
    courses,
    preference,
    limit=5
):
    print("AAAAAAAAAAAAAAAAAAAA")

    valid_timetables = generate_valid_timetables(
        courses,
        preference
    )
    
    print(
        "Generated Timetables:",
        len(valid_timetables)
    )

    sorted_timetables = sort_timetables_by_score(
        valid_timetables
    )
    
    # print("\nTOP RESULTS:\n")
    # for t in sorted_timetables[:10]:
    #     print(
    #         "score=",
    #         t["score"],
    #         "days=",
    #         t["days"],
    #         "gaps=",
    #         t["gaps"],
    #         "late=",
    #         t["late_lectures"]
    #     )

    return sorted_timetables[:limit]


# =====================================================
# BUILD COURSE DATA
# =====================================================

def build_course_data(
    db,
    selections
):

    courses_data = []

    for selection in selections:

        course_id = selection.course_id

        selected_group_id = selection.group_id

        selected_subgroup_id = selection.subgroup_id

        schedules = db.query(
            Schedule
        ).filter(
            Schedule.course_id == course_id
        ).all()

        lecture_groups = {}

        section_groups = {}

        for schedule in schedules:

            # =====================================
            # SKIP INVALID PERIODS
            # =====================================

            if not schedule.period:
                continue

            session_data = {

                "course_name":
                    schedule.course.course_name,

                "room":
                    schedule.room.name
                    if schedule.room else None,

                "day":
                    schedule.period.day_of_week,

                "start_time":
                    str(schedule.period.start_time),

                "end_time":
                    str(schedule.period.end_time)
            }

            # =====================================
            # LECTURE
            # ONLY SELECTED GROUP
            # =====================================

            if (
                schedule.group_id == selected_group_id
                and not schedule.subgroup_id
            ):

                group_id = schedule.group_id

                lecture_session = session_data.copy()

                lecture_session["type"] = "lecture"

                lecture_session["group"] = group_id

                if group_id not in lecture_groups:

                    lecture_groups[group_id] = []

                lecture_groups[group_id].append(
                    lecture_session
                )

            # =====================================
            # SECTION
            # ONLY SELECTED SUBGROUP
            # =====================================

            elif (
                schedule.subgroup_id
                == selected_subgroup_id
            ):

                subgroup_id = schedule.subgroup_id

                section_session = session_data.copy()

                section_session["type"] = "section"

                section_session["subgroup"] = subgroup_id

                if subgroup_id not in section_groups:

                    section_groups[subgroup_id] = []

                section_groups[subgroup_id].append(
                    section_session
                )

        # =====================================
        # APPEND COURSE
        # =====================================

        courses_data.append({

            "course_id":
                course_id,

            "lecture_groups":
                list(lecture_groups.values()),

            "section_groups":
                list(section_groups.values())
        })

    return courses_data



def build_optimization_course_data(
    db,
    course_ids
):

    courses_data = []

    for course_id in course_ids:

        schedules = db.query(
            Schedule
        ).filter(
            Schedule.course_id == course_id
        ).all()
        
        # if course_id == 2284:
        #     print("\nICS SCHEDULES\n")
            
        #     for s in schedules:
        #         print(
        #             "group=",
        #             s.group_id,
        #             "subgroup=",
        #             s.subgroup_id,
        #             "day=",
        #             s.period.day_of_week if s.period else None,
        #             "start=",
        #             s.period.start_time if s.period else None
        #         )


        lecture_groups = {}

        section_groups = {}

        for schedule in schedules:

            if not schedule.period:
                continue

            session_data = {
                "course_id": course_id,

                "course_name":
                    schedule.course.course_name,

                "room":
                    schedule.room.name
                    if schedule.room else None,

                "day":
                    schedule.period.day_of_week,

                "start_time":
                    str(schedule.period.start_time),

                "end_time":
                    str(schedule.period.end_time)
            }

            # =========================
            # LECTURES
            # =========================

            if (
                schedule.group_id
                and not schedule.subgroup_id
            ):

                group_id = schedule.group_id

                lecture_session = session_data.copy()

                lecture_session["type"] = "lecture"

                lecture_session["group"] = group_id

                if group_id not in lecture_groups:
                    lecture_groups[group_id] = []

                lecture_groups[group_id].append(
                    lecture_session
                )

            # =========================
            # SECTIONS
            # =========================

            elif schedule.subgroup_id:

                subgroup_id = schedule.subgroup_id

                section_session = session_data.copy()

                section_session["type"] = "section"

                section_session["subgroup"] = subgroup_id

                if subgroup_id not in section_groups:
                    section_groups[subgroup_id] = []

                section_groups[subgroup_id].append(
                    section_session
                )

        # =====================================
        # APPEND ONE COURSE ONLY
        # =====================================

        courses_data.append({

            "course_id":
                course_id,

            "lecture_groups":
                list(
                    lecture_groups.values()
                ),

            "section_groups":
                list(
                    section_groups.values()
                )
        })
        
        # if course_id == 2284:
        #     print("\nSECTION GROUP DETAILS\n")

        #     for i, group in enumerate(
        #         list(section_groups.values())[:10]
        #     ):
        #         print(
        #             "GROUP",
        #             i,
        #             "SIZE=",
        #             len(group)
        #         )
        #         for s in group:
        #             print(
        #                 s["subgroup"],
        #                 s["day"],
        #                 s["start_time"]
        #             )

    # =====================================
    # DEBUG
    # =====================================

    # print("\n" + "=" * 50)
    # print("COURSES DATA")
    # print("=" * 50)

    # for c in courses_data:

    #     print(
    #         f"COURSE {c['course_id']} | "
    #         f"LECTURES={len(c['lecture_groups'])} | "
    #         f"SECTIONS={len(c['section_groups'])}"
    #     )
        
        
    #     print("\nCOURSE =", c["course_id"])
        
    #     print(     
    #         "LECTURE GROUPS:",
    #         len(c["lecture_groups"])
    #     )
        
    #     print(
    #         "SECTION GROUPS:",
    #         len(c["section_groups"])
    #     )
        
    #     if c["lecture_groups"]:
    #         print(
    #             "LECTURE SAMPLE:",
    #             c["lecture_groups"][0]
    #         )
            
    #     if c["section_groups"]:
    #         print(
    #             "SECTION SAMPLE:",
    #             c["section_groups"][0]
    #         )

    return courses_data