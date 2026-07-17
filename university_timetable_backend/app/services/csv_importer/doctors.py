from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.models.doctors import Doctor
from app.models.staff import Staff
from app.models.levels import Level
from app.models.courses import Course
from app.services.csv_importer.common import (
    normalize_string,
    normalize_tracks,
)


def normalize_course_code(code: str) -> str:
    """
    Normalize course codes:
    "AI 414" -> "ai414"
    "ai414"  -> "ai414"
    """
    return code.replace(" ", "").lower()


def import_doctors_csv(*, reader, db: Session, dataset_id: int):
    seen = set()

    for row in reader:
        doctor_name = normalize_string(row.get("doctor_name"))
        raw_course_code = normalize_string(row.get("course_code"))
        course_name = normalize_string(row.get("course_name"))
        level_name = normalize_string(row.get("level"))
        tracks = normalize_tracks(row.get("track"))

        if not doctor_name or not level_name or not raw_course_code:
            continue

        # 🔑 normalize course code ONCE
        course_code = normalize_course_code(raw_course_code)
        track_value = ",".join(tracks) if tracks else None

        # 1️⃣ LEVEL
        level = (
            db.query(Level)
            .filter(
                Level.dataset_id == dataset_id,
                Level.level == level_name,
            )
            .first()
        )
        if not level:
            continue

        # 2️⃣ STAFF
        staff = (
            db.query(Staff)
            .filter(
                Staff.dataset_id == dataset_id,
                Staff.staff_member == doctor_name,
            )
            .first()
        )

        if not staff:
            staff = Staff(
                staff_member=doctor_name,
                role="doctor",
                dataset_id=dataset_id,
            )
            db.add(staff)
            db.flush()

        # 3️⃣ COURSE (ONE per dataset + normalized code)
        course = (
            db.query(Course)
            .filter(
                Course.dataset_id == dataset_id,
                Course.course_code == course_code,
            )
            .first()
        )

        if not course:
            course = Course(
                course_code=course_code,
                course_name=course_name,
                level_id=level.id,
                track=track_value,
                dataset_id=dataset_id,
            )
            db.add(course)
            try:
                db.flush()
            except IntegrityError:
                db.rollback()
                course = (
                    db.query(Course)
                    .filter(
                        Course.dataset_id == dataset_id,
                        Course.course_code == course_code,
                    )
                    .one()
                )

        # 4️⃣ DEDUP doctor-course
        key = (staff.id, course.id)
        if key in seen:
            continue
        seen.add(key)

        exists = (
            db.query(Doctor)
            .filter(
                Doctor.dataset_id == dataset_id,
                Doctor.staff_id == staff.id,
                Doctor.course_id == course.id,
            )
            .first()
        )

        if exists:
            continue

        # 5️⃣ INSERT DOCTOR
        db.add(
            Doctor(
                doctor_name=doctor_name,
                staff_id=staff.id,
                course_id=course.id,
                course_code=course_code,
                course_name=course_name,
                track=track_value,
                level_id=level.id,
                dataset_id=dataset_id,
            )
        )

    db.commit()
