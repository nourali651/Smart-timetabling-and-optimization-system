# app/services/scheduler/extractor.py

from __future__ import annotations
from collections import defaultdict, Counter
from .models import LectureSession, SectionSession
from .constraints import normalize_room_type


def _safe_get(obj, *attrs):
    for attr in attrs:
        if hasattr(obj, attr):
            val = getattr(obj, attr)
            if val not in (None, ""):
                return val
    return None


def extract_sessions(
    *,
    lectures_rows,
    sections_rows,
    groups_rows,
    subgroups_rows,
    courses_rows,
    logger=None,
):
    lectures = []
    sections = []

    # ----------------------------------
    # 1) GROUPS = SOURCE OF TRUTH
    # ----------------------------------
    level_groups = defaultdict(dict)

    for g in groups_rows:
        if g.type == "group":
            level_groups[g.level_id][g.id] = g

    # ----------------------------------
    # 2) Doctors by course — DEDUPED
    # ----------------------------------
    doctors_by_course = defaultdict(dict)
    for d in lectures_rows:
        key = d.course_id
        doctors_by_course[key][d.id] = d

    # ----------------------------------
    # 3) CREATE LECTURES
    # ----------------------------------
    course_by_id = {c.id: c for c in courses_rows}

    for course_id, doctors_map in doctors_by_course.items():
        doctors = list(doctors_map.values())
        if not doctors:
            continue

        course = course_by_id.get(course_id)
        if not course:
            continue

        level_id = course.level_id

        required = normalize_room_type(
            getattr(course, "required_room_type", None)
        ) or "hall"

        course_track = course.track

        # ===== TRACK-BASED =====
        if course_track:
            tracks = [t.strip() for t in course_track.split(",") if t.strip()]

            for idx, single_track in enumerate(tracks):
                doctor = doctors[idx % len(doctors)]

                lectures.append(
                    LectureSession(
                        course_id=course_id,
                        level_id=int(level_id),
                        doctor_id=doctor.id,
                        group_id=None,
                        track=single_track,
                        required_room_type=required,
                    )
                )

        # ===== GROUP-BASED =====
        else:
            groups = list(level_groups.get(level_id, {}).values())
            if not groups:
                continue

            doctor_idx = 0
            for group in groups:
                doctor = doctors[doctor_idx]

                lectures.append(
                    LectureSession(
                        course_id=course_id,
                        level_id=int(level_id),
                        doctor_id=doctor.id,
                        group_id=group.id,
                        track=None,
                        required_room_type=required,
                    )
                )

                doctor_idx = (doctor_idx + 1) % len(doctors)

    # ----------------------------------
    # FINAL LECTURE VALIDATION
    # ----------------------------------
    lectures = [
        l for l in lectures
        if l.group_id is not None or l.track is not None
    ]

    print("FINAL LECTURES:", len(lectures))

    # ----------------------------------
    # 4) SECTIONS
    # ----------------------------------

    subgroups_by_name = {
        sg.subgroup_name: sg
        for sg in subgroups_rows
    }

    course_track_by_id = {
        c.id: c.track
        for c in courses_rows
    }

    seen_section_keys = set()

    for row in sections_rows:
        course_id = _safe_get(row, "course_id")
        level_id = _safe_get(row, "level_id")
        assistant_id = row.id

        if None in (course_id, level_id, assistant_id):
            continue

        course = course_by_id.get(int(course_id))
        if course and getattr(course, "level_id", None) is not None:
            level_id = course.level_id

        required = normalize_room_type(
            _safe_get(row, "required_room_type", "room_type", "kind", "room_kind")
        ) or "lab"

        course_track = course_track_by_id.get(course_id)

        raw_groups = _safe_get(row, "groups")
        if not raw_groups:
            continue

        subgroup_names = [
            name.strip()
            for name in str(raw_groups).split(",")
            if name.strip()
        ]

        for subgroup_name in subgroup_names:
            sg = subgroups_by_name.get(subgroup_name)
            if not sg:
                continue

            key = (int(course_id), int(sg.id))
            if key in seen_section_keys:
                continue

            if course_track is not None:
                allowed_tracks = [t.strip().lower() for t in course_track.split(",")]
                is_multi_track = "," in course_track

                if is_multi_track:
                    if not sg.track or sg.track.lower() not in allowed_tracks:
                        continue
                else:
                    if sg.track and sg.track.lower() not in allowed_tracks:
                        continue

            # ✅ FIX هنا فقط
            if course_track is None:
                section_track = None
            else:
                section_track = sg.track or course_track

            sections.append(
                SectionSession(
                    course_id=int(course_id),
                    level_id=int(level_id),
                    assistant_id=int(assistant_id),
                    subgroup_id=int(sg.id),
                    track=section_track,
                    required_room_type=required,
                )
            )

            seen_section_keys.add(key)

    print("SECTIONS BY LEVEL:", Counter(s.level_id for s in sections))

    return lectures, sections