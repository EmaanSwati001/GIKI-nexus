"""
Read-only CourseHub Catalog Snapshot Builder for GIKI Nexus (Milestone 4).
Fetches or reads CourseHub's public read-only `/api/courses` catalog JSON,
links each CourseHub course offering to GIKI Nexus courses and programs without
inventing missing data, and writes `GIKI_Nexus_dataset/out/coursehub_resources.json`.
"""

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

COURSEHUB_API_URL = "https://giki-course-hub-backend.onrender.com/api/courses"
COURSEHUB_SITE_URL = "https://www.gikicoursehub.app"


def _norm_name(text: Optional[str]) -> str:
    return re.sub(r"\s+", " ", (text or "").strip().lower())


def build_snapshot_from_raw(raw_payload: Dict[str, Any], seed_dir: Path) -> Dict[str, Any]:
    """Normalize CourseHub `/api/courses` payload and cross-link to GIKI Nexus courses/programs."""
    courses_data = json.loads((seed_dir / "courses.json").read_text(encoding="utf-8"))
    programs_data = json.loads((seed_dir / "programs.json").read_text(encoding="utf-8"))

    nexus_courses = courses_data.get("courses", [])
    nexus_programs = programs_data.get("programs", [])

    by_exact_code: Dict[str, str] = {
        c["code"].strip(): c["code"] for c in nexus_courses if c.get("code")
    }
    by_upper_code: Dict[str, str] = {
        c["code"].strip().upper(): c["code"] for c in nexus_courses if c.get("code")
    }
    by_name: Dict[str, str] = {}
    for c in nexus_courses:
        nm = _norm_name(c.get("name"))
        if nm and nm not in by_name:
            by_name[nm] = c["code"]

    prog_by_ch_id: Dict[int, str] = {
        int(p["coursehub_program_id"]): p["id"]
        for p in nexus_programs
        if p.get("coursehub_program_id") is not None and p.get("id")
    }
    prog_by_name: Dict[str, str] = {
        _norm_name(p.get("name")): p["id"]
        for p in nexus_programs
        if p.get("name") and p.get("id")
    }

    resources: List[Dict[str, Any]] = []
    seen_ids = set()

    for fac in raw_payload.get("faculties", []):
        fac_short = (fac.get("name") or "").strip()
        fac_full = (fac.get("full_name") or "").strip()
        for prog in fac.get("programs", []):
            ch_prog_id = prog.get("id")
            prog_name = (prog.get("name") or "").strip()
            nexus_prog_id = (
                prog_by_ch_id.get(int(ch_prog_id)) if ch_prog_id is not None else None
            ) or prog_by_name.get(_norm_name(prog_name))

            for yr in prog.get("years", []):
                for sem in yr.get("semesters", []):
                    for c in sem.get("courses", []):
                        ch_course_id = c.get("id")
                        if ch_course_id is None or ch_course_id in seen_ids:
                            continue
                        seen_ids.add(ch_course_id)

                        code = (c.get("code") or "").strip()
                        alt_code = (c.get("alt_code") or "").strip() or None
                        name = (c.get("name") or "").strip()

                        nexus_code = (
                            by_exact_code.get(code)
                            or by_upper_code.get(code.upper())
                            or (by_exact_code.get(alt_code) if alt_code else None)
                            or (by_upper_code.get(alt_code.upper()) if alt_code else None)
                            or by_name.get(_norm_name(name))
                        )

                        resources.append({
                            "id": f"ch_{ch_course_id}",
                            "coursehub_course_id": int(ch_course_id),
                            "code": code,
                            "alt_code": alt_code,
                            "name": name,
                            "faculty": fac_short,
                            "faculty_full_name": fac_full,
                            "coursehub_program_id": ch_prog_id,
                            "program_name": prog_name,
                            "nexus_program_id": nexus_prog_id,
                            "nexus_course_code": nexus_code,
                            "year": c.get("year"),
                            "semester": c.get("semester"),
                            "curriculum": c.get("curriculum"),
                            "coursehub_url": f"{COURSEHUB_SITE_URL}/course/{ch_course_id}",
                            "match_status": "matched" if nexus_code else "coursehub_only",
                        })

    resources.sort(key=lambda r: (r["faculty"], r["program_name"], r.get("semester") or 99, r["code"]))

    return {
        "meta": {
            "source_url": COURSEHUB_API_URL,
            "website_url": COURSEHUB_SITE_URL,
            "snapshot_generated_at": datetime.now(timezone.utc).isoformat(),
            "read_only": True,
            "note": (
                "Authorized read-only snapshot from GIKI CourseHub's public /api/courses catalog. "
                "Provides verified course IDs and direct links to CourseHub course resource pages "
                "(notes, slides, past papers, lab manuals) without accessing CourseHub's private DB."
            ),
        },
        "count": len(resources),
        "matched_count": sum(1 for r in resources if r["match_status"] == "matched"),
        "resources": resources,
    }


def fetch_coursehub_live() -> Dict[str, Any]:
    """Fetch CourseHub `/api/courses` over IPv4 HTTP GET."""
    res = subprocess.run(
        ["curl.exe", "-4", "-m", "45", "-sL", COURSEHUB_API_URL],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    return json.loads(res.stdout)


def main():
    parser = argparse.ArgumentParser(description="Build read-only CourseHub resource snapshot.")
    parser.add_argument("--input-file", type=Path, default=None, help="Optional local CourseHub JSON file.")
    parser.add_argument(
        "--output",
        type=Path,
        default=PROJECT_ROOT / "GIKI_Nexus_dataset" / "out" / "coursehub_resources.json",
    )
    args = parser.parse_args()

    if args.input_file:
        text = args.input_file.read_text(encoding="utf-8")
        if "\nHTTP_CODE:" in text:
            text = text[: text.rfind("\nHTTP_CODE:")]
        raw_payload = json.loads(text)
    else:
        raw_payload = fetch_coursehub_live()

    seed_dir = PROJECT_ROOT / "GIKI_Nexus_dataset" / "out"
    snapshot = build_snapshot_from_raw(raw_payload, seed_dir=seed_dir)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"Saved {snapshot['count']} CourseHub resource links "
        f"({snapshot['matched_count']} matched to GIKI Nexus courses) -> {args.output}"
    )


if __name__ == "__main__":
    main()
