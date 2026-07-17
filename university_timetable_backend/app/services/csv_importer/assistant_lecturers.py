from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.models.staff import Staff
from app.models.assistant_lecturers import AssistantLecturer
from app.models.courses import Course
from app.models.levels import Level
from app.services.csv_importer.common import (
    normalize_string,
    normalize_groups,
)


def normalize_course_code(code: str) -> str:
    """
    Normalize course codes:
    "AI 414" -> "ai414"
    """
    return code.replace(" ", "").lower()


def import_assistant_lecturers_csv(*, reader, db: Session, dataset_id: int):
    seen = set()

    for row in reader:
        staff_name = normalize_string(row.get("staff_member"))
        raw_course_code = normalize_string(row.get("course_code"))
        course_name = normalize_string(row.get("course_name"))
        level_name = normalize_string(row.get("level"))
        groups = normalize_groups(row.get("groups"))

        # ❌ skip invalid rows
        if not staff_name or not raw_course_code or not level_name:
            continue

        # 🔑 normalize course code ONCE
        course_code = normalize_course_code(raw_course_code)

        # 1️⃣ GET STAFF
        staff = (
            db.query(Staff)
            .filter(
                Staff.staff_member == staff_name,
                Staff.dataset_id == dataset_id,
            )
            .first()
        )

        if not staff:
            continue

        # 2️⃣ GET LEVEL
        level = (
            db.query(Level)
            .filter(
                Level.level == level_name,
                Level.dataset_id == dataset_id,
            )
            .first()
        )

        if not level:
            continue

        # 3️⃣ GET COURSE (DO NOT CREATE RANDOMLY)
        course = (
            db.query(Course)
            .filter(
                Course.course_code == course_code,
                Course.dataset_id == dataset_id,
            )
            .first()
        )

        # 🚫 If course does not exist → SKIP
        # Doctors importer is the source of truth
        if not course:
            continue

        # 4️⃣ DEDUP (CSV + DB)
        key = (staff.id, course.id)
        if key in seen:
            continue
        seen.add(key)

        exists = (
            db.query(AssistantLecturer)
            .filter(
                AssistantLecturer.staff_id == staff.id,
                AssistantLecturer.course_id == course.id,
                AssistantLecturer.dataset_id == dataset_id,
            )
            .first()
        )

        if exists:
            continue

        # 5️⃣ INSERT ASSISTANT LECTURER
        db.add(
            AssistantLecturer(
                staff_member=staff.staff_member,
                scientific_degree="assistant lecturer",
                staff_id=staff.id,
                course_id=course.id,
                course_code=course.course_code,
                course_name=course.course_name,
                level_id=level.id,
                groups=",".join(groups) if groups else None,
                dataset_id=dataset_id,
            )
        )

    db.commit()
