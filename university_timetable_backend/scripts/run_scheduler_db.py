print("🔥 RUN SCHEDULER FILE LOADED")

from sqlalchemy import text
from app.core.database import SessionLocal
from app.services.scheduler.persistence import generate_and_persist_schedule
from app.services.scheduler.validation import check_all_conflicts
import logging

logging.basicConfig(level=logging.WARNING)


def main():
    print("🚀 RUN SCHEDULER MAIN STARTED")

    db = SessionLocal()

    # ==============================
    # 🔍 DATABASE DIAGNOSTICS
    # ==============================
    db_info = db.execute(
        text("""
            SELECT
                current_database()      AS db_name,
                inet_server_addr()      AS host,
                inet_server_port()      AS port,
                current_user            AS user
        """)
    ).fetchone()

    print("🧠 Connected to database:")
    print(f"   - Database : {db_info.db_name}")
    print(f"   - Host     : {db_info.host}")
    print(f"   - Port     : {db_info.port}")
    print(f"   - User     : {db_info.user}")
    print("==============================")

    # ==============================
    # 🚀 RUN SCHEDULER
    # ==============================
    dataset_id = 15
    result, rule_conflicts = generate_and_persist_schedule(
        db=db,
        dataset_id=dataset_id,
        user_id=4,
    )

    print("==============================")
    print("✅ Scheduled sessions:", len(result.rows))
    print("❌ Failed sessions:", len(result.failures))
    print("==============================")

    # RULE 1 & 2: Lecture vs Section overlap check
    group_v = rule_conflicts.get("group_violations", [])
    track_v = rule_conflicts.get("track_violations", [])
    print("\n📋 Lecture–Section rule check (RULE 1 & 2):")
    print(f"   Group lecture + subgroup section conflicts: {len(group_v)}")
    print(f"   Track lecture + subgroup section conflicts: {len(track_v)}")
    if group_v or track_v:
        print("   ⚠️ Violations found – conflicting sessions:")
        for lec, sec in (group_v + track_v)[:5]:
            print(f"      Lecture (course={lec.course_id}, group={lec.group_id}, track={lec.track})")
            print(f"      vs Section (course={sec.course_id}, subgroup={sec.subgroup_id}) @ {sec.day} {sec.start_time}-{sec.end_time}")
    else:
        print("   ✅ No lecture–section overlap conflicts.")
    print("==============================")

    # Conflict check on generated timetable
    conflicts = check_all_conflicts(result.rows)
    print("\n📋 Conflict check (0 = OK):")
    for name, clist in conflicts.items():
        count = len(clist)
        status = "✅" if count == 0 else "❌"
        print(f"   {status} {name}_conflicts: {count}")
    if any(len(clist) > 0 for clist in conflicts.values()):
        print("   ⚠️ Timetable has conflicts – review above.")
    else:
        print("   ✅ No conflicts detected.")
    print("==============================")

    if result.failures:
        print("\n❌ First failures:")
        for f in result.failures[:5]:
            print(f)

    # ==============================
    # 🔎 VERIFY INSERT COUNT
    # ==============================
    count = db.execute(
        text("SELECT COUNT(*) FROM schedule WHERE dataset_id = :ds"),
        {"ds": dataset_id}
    ).scalar()

    print("==============================")
    print(f"📊 Rows in schedule table (dataset_id={dataset_id}):", count)
    print("==============================")

    db.close()


if __name__ == "__main__":
    main()
