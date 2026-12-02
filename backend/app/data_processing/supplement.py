"""
Merge GIKI_Nexus_dataset/out/supplement.json into the raw records before cleaning.

The supplement (built by GIKI_Nexus_dataset/scripts/build_supplement.py from
giki.edu.pk pages and the 2025 prospectus) only fills fields that are empty in
the seed data and adds records that don't exist yet. It never overwrites a
value. Every added value carries a *_source field pointing at where it came from.
"""

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

# Extra fields kept through cleaning (see entities.process_*)
COURSE_EXTRA_FIELDS = ("level", "description_source", "credits_source", "data_source")
UNIT_EXTRA_FIELDS = ("description", "description_source", "head", "head_source", "website")
PROGRAM_EXTRA_FIELDS = (
    "level", "description", "description_source", "specializations", "source_url",
    "total_credit_hours", "total_credit_hours_source", "total_credit_hours_reported",
)


def load_supplement(*candidates: Path) -> Optional[Dict[str, Any]]:
    for path in candidates:
        if path and path.is_file():
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
    return None


def _is_empty(value: Any) -> bool:
    return value is None or value == "" or value == [] or value == {}


def _fill(record: Dict[str, Any], updates: Dict[str, Any]) -> int:
    """Set fields that are empty in `record`. Returns how many were filled."""
    filled = 0
    for key, value in updates.items():
        if _is_empty(record.get(key)) and not _is_empty(value):
            record[key] = value
            filled += 1
    return filled


def apply_supplement(
    supplement: Optional[Dict[str, Any]],
    raw_units: List[Dict[str, Any]],
    raw_courses: List[Dict[str, Any]],
    raw_programs: List[Dict[str, Any]],
    raw_publications: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, int]:
    """Fill gaps and append new records in place. Returns merge statistics."""
    stats = {"courses_filled": 0, "courses_added": 0, "units_filled": 0, "programs_filled": 0,
             "programs_added": 0, "publications_added": 0}
    if not supplement:
        return stats

    if raw_publications is not None:
        existing = {(p.get("faculty_id"), (p.get("citation") or "").strip().lower()) for p in raw_publications}
        for pub in supplement.get("new_publications") or []:
            key = (pub.get("faculty_id"), (pub.get("citation") or "").strip().lower())
            if pub.get("faculty_id") and pub.get("citation") and key not in existing:
                raw_publications.append(dict(pub))
                existing.add(key)
                stats["publications_added"] += 1

    courses_by_code = {c.get("code"): c for c in raw_courses}
    for code, updates in (supplement.get("course_updates") or {}).items():
        course = courses_by_code.get(code)
        if course is not None and _fill(course, updates):
            stats["courses_filled"] += 1
    for new in supplement.get("new_courses") or []:
        if new.get("code") and new["code"] not in courses_by_code:
            raw_courses.append(dict(new))
            courses_by_code[new["code"]] = new
            stats["courses_added"] += 1

    units_by_id = {u.get("id"): u for u in raw_units}
    for unit_id, updates in (supplement.get("unit_updates") or {}).items():
        unit = units_by_id.get(unit_id)
        if unit is not None and _fill(unit, updates):
            stats["units_filled"] += 1

    programs_by_id = {p.get("id"): p for p in raw_programs}
    for program_id, updates in (supplement.get("program_updates") or {}).items():
        program = programs_by_id.get(program_id)
        if program is not None and _fill(program, updates):
            stats["programs_filled"] += 1
    for new in supplement.get("new_programs") or []:
        if new.get("id") and new["id"] not in programs_by_id:
            raw_programs.append({k: v for k, v in new.items() if k != "evidence"})
            programs_by_id[new["id"]] = new
            stats["programs_added"] += 1

    logger.info("Applied dataset supplement: %s", stats)
    return stats
