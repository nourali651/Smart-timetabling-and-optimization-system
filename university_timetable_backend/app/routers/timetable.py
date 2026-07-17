from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import text
import csv
import io

from app.core.database import get_db
from app.dependencies import get_current_user

from app.models.datasets import Dataset
from app.models.schedule import Schedule
from app.models.timetables import Timetable
from app.models.courses import Course
from app.models.groups import Group
from app.models.rooms import Room
from app.models.doctors import Doctor
from app.models.levels import Level
from app.models.periods import Period

from app.services.timetable_service import generate_timetable_for_dataset
from app.services.scheduler.optimizer import TimetableOptimizer

router = APIRouter(tags=["Timetable"])


# =====================================================
# GENERATE TIMETABLE
# =====================================================
@router.post("/generate")
def generate_timetable(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):

    dataset = (
        db.query(Dataset)
        .filter(Dataset.user_id == current_user.id)
        .order_by(Dataset.created_at.desc())
        .first()
    )

    if not dataset:
        raise HTTPException(
            status_code=400,
            detail="No dataset found. Please create a dataset first.",
        )

    result = generate_timetable_for_dataset(
        db=db,
        dataset_id=dataset.id,
        user_id=current_user.id,
    )

    return {
        "message": "Timetable generated successfully",
        "dataset_id": dataset.id,
        "scheduled_sessions": len(result.rows),
        "failed_sessions": len(result.failures),
    }


# =====================================================
# OPTIMIZE TIMETABLE
# =====================================================
@router.post("/optimize")
def optimize_timetable(
    mode: str = "balanced",
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):

    dataset = (
        db.query(Dataset)
        .filter(Dataset.user_id == current_user.id)
        .order_by(Dataset.created_at.desc())
        .first()
    )

    if not dataset:
        raise HTTPException(
            status_code=400,
            detail="No dataset found.",
        )

    optimizer = TimetableOptimizer(
        db=db,
        dataset_id=dataset.id,
        mode=mode,
    )

    # Metrics before optimization
    before_gaps = optimizer.student_gap_penalty()
    before_staff = optimizer.staff_balance_penalty()
    before_score = optimizer.raw_score()

    # Run optimizer
    optimizer.optimize()

    # Metrics after optimization
    after_gaps = optimizer.student_gap_penalty()
    after_staff = optimizer.staff_balance_penalty()
    after_score = optimizer.raw_score()

    def improvement(before, after):
        if before == 0:
            return 0
        return round(((before - after) / before) * 100, 2)

    return {
    "message": "Optimization completed",
    "mode": mode,
    "student_gaps_before": before_gaps,
    "student_gaps_after": after_gaps,
    "student_gap_improvement_percent": improvement(before_gaps, after_gaps),
    "staff_balance_before": before_staff,
    "staff_balance_after": after_staff,
    "staff_balance_improvement_percent": improvement(before_staff, after_staff),
    }


# =====================================================
# EXPORT GENERATED TIMETABLE (VERSION 1)
# =====================================================
@router.get("/export/generated")
def export_generated_timetable(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):

    dataset = (
        db.query(Dataset)
        .filter(Dataset.user_id == current_user.id)
        .order_by(Dataset.created_at.desc())
        .first()
    )

    if not dataset:
        raise HTTPException(status_code=400, detail="No dataset found.")

    timetable = (
        db.query(Timetable)
        .filter(
            Timetable.dataset_id == dataset.id,
            Timetable.version == 1
        )
        .first()
    )

    if not timetable:
        raise HTTPException(status_code=400, detail="Generated timetable not found.")

    return _export_csv(db, timetable.id, "generated_timetable_v1.csv")


# =====================================================
# EXPORT OPTIMIZED TIMETABLE (LATEST VERSION > 1)
# =====================================================
@router.get("/export/optimized")
def export_optimized_timetable(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):

    dataset = (
        db.query(Dataset)
        .filter(Dataset.user_id == current_user.id)
        .order_by(Dataset.created_at.desc())
        .first()
    )

    if not dataset:
        raise HTTPException(status_code=400, detail="No dataset found.")

    timetable = (
        db.query(Timetable)
        .filter(
            Timetable.dataset_id == dataset.id,
            Timetable.version > 1
        )
        .order_by(Timetable.version.desc())
        .first()
    )

    if not timetable:
        raise HTTPException(status_code=400, detail="No optimized timetable found.")

    filename = f"optimized_timetable_v{timetable.version}.csv"

    return _export_csv(db, timetable.id, filename)


# =====================================================
# CSV EXPORT FUNCTION
# =====================================================
def _export_csv(db: Session, timetable_id: int, filename: str):

    query = text("""
        SELECT
            c.course_code,
            c.course_name,
            l.level,
            s.track,
            CASE
                WHEN s.doctor_id IS NOT NULL THEN 'lecture'
                ELSE 'section'
            END AS session_type,
            g.group_name,
            sg.subgroup_name,
            p.day_of_week AS day,
            p.start_time,
            p.end_time,
            r.name AS room,
            d.doctor_name AS doctor,
            a.staff_member AS assistant
        FROM schedule s
        JOIN courses c ON s.course_id = c.id
        JOIN levels l ON c.level_id = l.id
        JOIN periods p ON s.period_id = p.id
        JOIN rooms r ON s.room_id = r.id
        LEFT JOIN doctors d ON s.doctor_id = d.id
        LEFT JOIN assistant_lecturers a ON s.assistant_id = a.id
        LEFT JOIN groups g ON s.group_id = g.id
        LEFT JOIN subgroups sg ON s.subgroup_id = sg.id
        WHERE s.timetable_id = :timetable_id
        ORDER BY
            l.level,
            p.day_of_week,
            p.start_time,
            session_type DESC,
            c.course_code
    """)

    result = db.execute(query, {"timetable_id": timetable_id})

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow(result.keys())

    for row in result.fetchall():
        writer.writerow(row)

    output.seek(0)

    return StreamingResponse(
        output,
        media_type="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename={filename}"
        },
    )


# =====================================================
# PREVIEW TIMETABLE BY LEVEL (LATEST VERSION)
# =====================================================
@router.get("/{level}")
def get_timetable_by_level(
    level: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):

    dataset = (
        db.query(Dataset)
        .filter(Dataset.user_id == current_user.id)
        .order_by(Dataset.created_at.desc())
        .first()
    )

    if not dataset:
        raise HTTPException(
            status_code=400,
            detail="No dataset found for this user.",
        )

    timetable = (
        db.query(Timetable)
        .filter(Timetable.dataset_id == dataset.id)
        .order_by(Timetable.version.desc())
        .first()
    )

    if not timetable:
        raise HTTPException(status_code=400, detail="No timetable generated.")

    results = (
        db.query(
            Period.day_of_week.label("day_of_week"),
            Period.start_time,
            Period.end_time,
            Course.course_name.label("course_name"),
            Group.group_name.label("group_name"),
            Room.name.label("room_name"),
            Doctor.doctor_name.label("doctor_name"),
        )
        .select_from(Schedule)
        .join(Course, Course.id == Schedule.course_id)
        .join(Period, Period.id == Schedule.period_id)
        .join(Room, Room.id == Schedule.room_id)
        .join(Group, Group.id == Schedule.group_id)
        .outerjoin(Doctor, Doctor.id == Schedule.doctor_id)
        .join(Level, Level.id == Course.level_id)
        .filter(Schedule.timetable_id == timetable.id)
        .filter(Level.level == str(level))
        .order_by(Period.day_of_week, Period.start_time)
        .all()
    )

    return [
        {
            "day_of_week": r.day_of_week,
            "start_time": r.start_time,
            "end_time": r.end_time,
            "course_name": r.course_name,
            "group_name": r.group_name,
            "room_name": r.room_name,
            "doctor_name": r.doctor_name,
        }
        for r in results
    ]

@router.get("/student/timetable")
def get_student_timetable(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    return []