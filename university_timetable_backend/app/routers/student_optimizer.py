from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies import get_current_user

from app.models.student_selection import StudentSelection

from app.schemas.student_optimization import (
    StudentOptimizationRequest
)


from app.services.student_optimizer import (
    build_optimization_course_data,
    get_best_timetables,
)

router = APIRouter(
    prefix="/student",
    tags=["Student Optimization"]
)


@router.post("/optimize")
def optimize_student_timetable(
    
    request: StudentOptimizationRequest,

    db: Session = Depends(get_db),

    current_user=Depends(get_current_user),
):
    print("OPTIMIZE ENDPOINT HIT")



    # =====================================
    # GET STUDENT SELECTIONS
    # =====================================

    selections = (

        db.query(StudentSelection)

        .filter(
            StudentSelection.user_id
            == current_user.id
        )

        .all()
    )

    # =====================================
    # NO SELECTIONS
    # =====================================

    if not selections:

        return {
            "message":
            "No selected courses found."
        }

    # =====================================
    # BUILD COURSES DATA
    # =====================================

    course_ids = list({

    selection.course_id

    for selection in selections
    })

    courses_data = build_optimization_course_data(
        db,
        course_ids
        )

    # =====================================
    # GET BEST TIMETABLES
    # =====================================

    best_timetables = get_best_timetables(
        courses_data,
        request.preference
    )

    # =====================================
    # NO VALID TIMETABLE
    # =====================================

    if not best_timetables:

        return {
            "message":
            "No valid timetable found."
        }

    best = best_timetables[0]

    # =====================================
    # RETURN BEST TIMETABLE
    # =====================================

    return {
        

        "score":
            best["score"],

        "preference":
            request.preference,

        "days":
            best["days"],

        "gaps":
            best["gaps"],

        "late_lectures":
            best["late_lectures"],

        "timetable":
            best["timetable"]         
    }