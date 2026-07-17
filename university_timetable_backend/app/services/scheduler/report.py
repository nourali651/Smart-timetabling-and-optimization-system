# Scheduling reports & errors
# app/services/report.py

from collections import Counter, defaultdict
from typing import Dict, List

from app.services.scheduler.models import AllocationResult, ScheduleRow, AllocationFailure

# ======================
# MAIN REPORT
# ======================

def build_allocation_report(result: AllocationResult) -> Dict:
    """
    Builds a structured report from AllocationResult.
    Safe to serialize as JSON.
    """

    rows = result.rows
    failures = result.failures

    return {
        "summary": _summary(rows, failures),
        "by_session_type": _by_session_type(rows, failures),
        "by_track": _by_track(rows, failures),
        "failure_reasons": _failure_reasons(failures),
        "coverage": {
            "levels": _coverage_by_level(rows),
            "groups": _coverage_by_group(rows),
            "subgroups": _coverage_by_subgroup(rows),
            "tracks": _coverage_by_track(rows),
        },
    }

# ======================
# SUMMARY
# ======================

def _summary(rows: List[ScheduleRow], failures: List[AllocationFailure]) -> Dict:
    total = len(rows) + len(failures)
    return {
        "total_sessions": total,
        "scheduled_sessions": len(rows),
        "failed_sessions": len(failures),
        "success_rate": (len(rows) / total) if total else 1.0,
    }

# ======================
# BREAKDOWN
# ======================

def _by_session_type(
    rows: List[ScheduleRow],
    failures: List[AllocationFailure],
) -> Dict:
    scheduled = Counter(r.session_type for r in rows)
    failed = Counter(f.session_type for f in failures)

    return {
        "lecture": {
            "scheduled": scheduled.get("lecture", 0),
            "failed": failed.get("lecture", 0),
        },
        "section": {
            "scheduled": scheduled.get("section", 0),
            "failed": failed.get("section", 0),
        },
    }

def _by_track(
    rows: List[ScheduleRow],
    failures: List[AllocationFailure],
) -> Dict:
    """
    Track -> {scheduled: int, failed: int, by_session_type: {lecture, section}}
    """
    track_stats = defaultdict(lambda: {"scheduled": 0, "failed": 0, "by_session_type": {"lecture": 0, "section": 0}})

    for r in rows:
        t = r.track or "UNASSIGNED"
        track_stats[t]["scheduled"] += 1
        track_stats[t]["by_session_type"][r.session_type] += 1

    for f in failures:
        t = f.track or "UNASSIGNED"
        track_stats[t]["failed"] += 1
        stype = f.session_type
        track_stats[t]["by_session_type"][stype] += 0  # we count only scheduled in by_session_type

    return dict(track_stats)


def _failure_reasons(failures: List[AllocationFailure]) -> Dict[str, int]:
    return dict(Counter(f.reason for f in failures))

# ======================
# COVERAGE
# ======================

def _coverage_by_level(rows: List[ScheduleRow]) -> Dict[int, int]:
    counter = Counter()
    for r in rows:
        counter[r.level_id] += 1
    return dict(counter)

def _coverage_by_group(rows: List[ScheduleRow]) -> Dict[int, int]:
    counter = Counter()
    for r in rows:
        if r.group_id is not None:
            counter[r.group_id] += 1
    return dict(counter)

def _coverage_by_subgroup(rows: List[ScheduleRow]) -> Dict[int, int]:
    counter = Counter()
    for r in rows:
        if r.subgroup_id is not None:
            counter[r.subgroup_id] += 1
    return dict(counter)

def _coverage_by_track(rows: List[ScheduleRow]) -> Dict[str, int]:
    """
    track -> number of scheduled sessions
    """
    counter = Counter()
    for r in rows:
        t = r.track or "UNASSIGNED"
        counter[t] += 1
    return dict(counter)
