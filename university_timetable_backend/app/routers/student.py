from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.dependencies import get_current_user, get_db

from app.models.users import User
from app.models.student_selection import (
    StudentSelection,
    OptimizationRequest
)

from app.models.schedule import Schedule

from app.services.student_optimizer import (
    build_optimization_course_data,
    generate_valid_timetables,
    sort_timetables_by_score,
)

router = APIRouter()


# =====================================================
# AVAILABLE COURSES + GROUPS + SECTIONS
# =====================================================

@router.get("/student/timetable")
def get_student_timetable(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    query = text("""
        SELECT   
            c.id AS course_id,  
            c.course_code,
            c.course_name,
                 
            g.id AS group_id,
            sg.id AS subgroup_id,

            CASE
                WHEN s.doctor_id IS NOT NULL THEN 'lecture'
                ELSE 'section'
            END AS session_type,

            g.group_name,
            sg.subgroup_name,

            p.day_of_week AS day,
            p.start_time,
            p.end_time,

            r.name AS room

        FROM schedule s  

        JOIN courses c ON s.course_id = c.id  
        JOIN periods p ON s.period_id = p.id  
        JOIN rooms r ON s.room_id = r.id  

        LEFT JOIN groups g ON s.group_id = g.id  
        LEFT JOIN subgroups sg ON s.subgroup_id = sg.id  

        WHERE 
            s.dataset_id = :dataset_id
            AND c.level_id = :level_id
            AND (
                s.track = :track
                OR s.track IS NULL
            )

        ORDER BY 
            c.course_code,
            p.day_of_week,
            p.start_time
    """)

    rows = db.execute(query, {
        "dataset_id": current_user.dataset_id,
        "level_id": current_user.level_id,
        "track": current_user.track
    }).fetchall()

    courses = {}

    for row in rows:

        row = dict(row._mapping)

        key = row["course_code"]

        if key not in courses:

            courses[key] = {
                "course_code": row["course_code"],
                "course_name": row["course_name"],
                "course_id": row["course_id"],
                "lectures": [],
                "sections": []
            }

        session = {
            "course_id": row["course_id"],
            "group_id": row["group_id"],
            "subgroup_id": row["subgroup_id"],

            "day": row["day"],

            "start_time": str(row["start_time"]),
            "end_time": str(row["end_time"]),

            "room": row["room"],

            "group": row["group_name"],
            "subgroup": row["subgroup_name"]
        }

        if row["session_type"] == "lecture":

            courses[key]["lectures"].append(session)

        else:

            courses[key]["sections"].append(session)

    return list(courses.values())


# =====================================================
# SAVE STUDENT REGISTRATION
# =====================================================

@router.post("/student/register")
async def register_student(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    data = await request.json()

    # Delete old selections
    db.execute(text("""
        DELETE FROM student_selections 
        WHERE user_id = :user_id
    """), {
        "user_id": current_user.id
    })

    # Insert new selections
    for item in data:

        lecture = item.get("lecture")
        section = item.get("section")

        db.execute(text("""
            INSERT INTO student_selections 
            (user_id, course_id, group_id, subgroup_id)
            VALUES (
                :user_id,
                :course_id,
                :group_id,
                :subgroup_id
            )
        """), {

            "user_id": current_user.id,

            "course_id":
                lecture.get("course_id")
                if lecture else None,

            "group_id":
                lecture.get("group_id")
                if lecture else None,

            "subgroup_id":
                section.get("subgroup_id")
                if section else None
        })

    db.commit()

    return {
        "success": True,
        "message": "Registration saved successfully"
    }


# =====================================================
# VIEW MY TIMETABLE
# =====================================================

@router.get("/student/my-timetable")
def get_my_timetable(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    query = text("""

SELECT 
    c.course_name,

    g.group_name,
    sg.subgroup_name,

    p.day_of_week,
    p.start_time,
    p.end_time,

    r.name AS room,

    CASE
        WHEN s.doctor_id IS NOT NULL THEN 'lecture'
        ELSE 'section'
    END AS type

FROM student_selections ss

JOIN schedule s 
    ON s.course_id = ss.course_id
    AND (
        (s.group_id IS NOT NULL AND s.group_id = ss.group_id)
        OR
        (s.subgroup_id IS NOT NULL AND s.subgroup_id = ss.subgroup_id)
    )

LEFT JOIN periods p ON s.period_id = p.id
LEFT JOIN rooms r ON s.room_id = r.id
LEFT JOIN courses c ON c.id = s.course_id

LEFT JOIN groups g ON s.group_id = g.id
LEFT JOIN subgroups sg ON s.subgroup_id = sg.id

WHERE ss.user_id = :user_id

ORDER BY p.day_of_week, p.start_time

""")

    result = db.execute(
        query,
        {"user_id": current_user.id}
    ).mappings().all()

    return [
        {
            **row,
            "group": row["group_name"],
            "subgroup": row["subgroup_name"]
        }
        for row in result
    ]


# =====================================================
# OPTIMIZE TIMETABLE
# =====================================================

@router.post("/student/optimize")
def optimize_timetable(
    preference_data: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    preference = preference_data.get(
        "preference",
        "minimize_days"
    )

    # -------------------------------------------------
    # GET STUDENT SELECTED COURSES
    # -------------------------------------------------

    selections = db.query(
        StudentSelection
    ).filter(
        StudentSelection.user_id == current_user.id
    ).all()

    # Extract course IDs
    course_ids = []

    for selection in selections:

        if selection.course_id not in course_ids:

            course_ids.append(
                selection.course_id
            )

    # -------------------------------------------------
    # BUILD COURSE DATA FROM DB
    # -------------------------------------------------

    course_ids = list({
        selection.course_id
        for selection in selections
  })
    
    courses_data = build_optimization_course_data(
        db,
        course_ids
    )



    # -------------------------------------------------
    # GENERATE VALID TIMETABLES
    # -------------------------------------------------

    valid_timetables = generate_valid_timetables(
        courses_data,
        preference
    )
    
    print("Generated:", len(valid_timetables))

    # -------------------------------------------------
    # SORT TIMETABLES
    # -------------------------------------------------

    sorted_timetables = sort_timetables_by_score(
        valid_timetables
    )

    # -------------------------------------------------
    # RETURN BEST TIMETABLE
    # -------------------------------------------------

    best_timetable = (
        sorted_timetables[0]
        if sorted_timetables
        else None
    )
    
    print("\nBEST TIMETABLE\n")
    for s in best_timetable["timetable"]:
        print(
            s["course_name"],
            s["type"],
            s["day"],
            s["start_time"]
        )

    return {
        "success": True,

        "count":
            len(sorted_timetables),

        "best_timetable":
            best_timetable
    }