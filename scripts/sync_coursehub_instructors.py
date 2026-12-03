"""
Sync course-to-instructor mappings from GIKI CourseHub's public `/api/courses/<id>` API.

Reads `data/processed/coursehub_resources.json` and `data/processed/coursehub_instructor_links.json`,
fetches each course offering's public metadata (`course_instructors` and `file_instructors`) from
`https://giki-course-hub-backend.onrender.com/api/courses/<id>`, resolves CourseHub instructor
names to verified GIKI Nexus faculty IDs where matched, saves incremental progress, and writes:
  1. `data/processed/coursehub_course_instructors.json`
  2. Updates `course_instructors` / `file_instructors` in `data/processed/coursehub_resources.json`.
"""

from __future__ import annotations

import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data" / "processed"
COURSEHUB_API_BASE = "https://giki-course-hub-backend.onrender.com/api/courses"


def fetch_one_course(client: httpx.Client, course_id: int) -> Dict[str, Any]:
    """Fetch public course detail (course_instructors + file_instructors) for one CourseHub ID."""
    url = f"{COURSEHUB_API_BASE}/{course_id}"
    last_err = ""
    for attempt in range(3):
        try:
            time.sleep(0.18)
            resp = client.get(url, timeout=15.0)
            if resp.status_code == 200:
                payload = resp.json()
                return {
                    "coursehub_course_id": course_id,
                    "ok": True,
                    "course_instructors": payload.get("course_instructors") or [],
                    "file_instructors": payload.get("file_instructors") or [],
                }
            if resp.status_code == 404:
                return {
                    "coursehub_course_id": course_id,
                    "ok": True,
                    "not_found": True,
                    "course_instructors": [],
                    "file_instructors": [],
                }
            last_err = f"HTTP {resp.status_code}"
            if resp.status_code == 429:
                retry_after = resp.headers.get("retry-after")
                wait_s = float(retry_after) if retry_after and retry_after.isdigit() else (8.0 * (attempt + 1))
                time.sleep(min(wait_s, 20.0))
                continue
        except Exception as exc:
            last_err = str(exc)
        time.sleep(0.5 * (attempt + 1))
    return {
        "coursehub_course_id": course_id,
        "ok": False,
        "error": last_err,
        "course_instructors": [],
        "file_instructors": [],
    }


def _write_outputs(
    resources_raw: Dict[str, Any],
    resources: List[Dict[str, Any]],
    res_path: Path,
    out_path: Path,
    failed_count: int,
) -> Dict[str, Any]:
    mappings_by_course: Dict[str, Dict[str, Any]] = {}
    offerings_with_instructors = 0

    for r in resources:
        cid = int(r["coursehub_course_id"])
        c_insts = r.get("course_instructors") or []
        f_insts = r.get("file_instructors") or []
        if c_insts or f_insts:
            offerings_with_instructors += 1

        codes = {
            c.strip().upper()
            for c in (r.get("nexus_course_code"), r.get("code"), r.get("alt_code"))
            if isinstance(c, str) and c.strip()
        }
        for code in codes:
            bucket = mappings_by_course.setdefault(
                code,
                {
                    "course_code": code,
                    "course_name": r.get("name"),
                    "course_instructors": [],
                    "file_instructors": [],
                },
            )
            for inst in c_insts:
                entry = {
                    **inst,
                    "program_name": r.get("program_name"),
                    "faculty_unit": r.get("faculty"),
                    "coursehub_course_id": cid,
                    "coursehub_url": r.get("coursehub_url"),
                }
                if not any(
                    x["name"].lower() == entry["name"].lower()
                    and x.get("program_name") == entry.get("program_name")
                    for x in bucket["course_instructors"]
                ):
                    bucket["course_instructors"].append(entry)
            for inst in f_insts:
                entry = {
                    **inst,
                    "program_name": r.get("program_name"),
                    "faculty_unit": r.get("faculty"),
                    "coursehub_course_id": cid,
                    "coursehub_url": r.get("coursehub_url"),
                }
                if not any(
                    x["name"].lower() == entry["name"].lower()
                    and x.get("program_name") == entry.get("program_name")
                    for x in bucket["file_instructors"]
                ):
                    bucket["file_instructors"].append(entry)

    res_path.write_text(json.dumps(resources_raw, ensure_ascii=False, indent=2), encoding="utf-8")

    out_payload = {
        "meta": {
            "source": COURSEHUB_API_BASE,
            "synced_at": datetime.now(timezone.utc).isoformat(),
            "total_offerings": len(resources),
            "synced_offerings": sum(1 for r in resources if r.get("instructors_synced") is True),
            "offerings_with_instructors": offerings_with_instructors,
            "failed_fetches": failed_count,
            "courses_with_course_instructors": sum(
                1 for v in mappings_by_course.values() if v["course_instructors"]
            ),
            "courses_with_file_instructors": sum(
                1 for v in mappings_by_course.values() if v["file_instructors"]
            ),
        },
        "by_course": dict(sorted(mappings_by_course.items())),
    }
    out_path.write_text(json.dumps(out_payload, ensure_ascii=False, indent=2), encoding="utf-8")
    seed_dir = PROJECT_ROOT / "GIKI_Nexus_dataset" / "out"
    if seed_dir.exists():
        (seed_dir / "coursehub_resources.json").write_text(
            json.dumps(resources_raw, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        (seed_dir / "coursehub_course_instructors.json").write_text(
            json.dumps(out_payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    return out_payload


def main() -> None:
    res_path = DATA_DIR / "coursehub_resources.json"
    links_path = DATA_DIR / "coursehub_instructor_links.json"
    fac_path = DATA_DIR / "faculty.json"
    out_path = DATA_DIR / "coursehub_course_instructors.json"

    resources_raw = json.loads(res_path.read_text(encoding="utf-8"))
    resources: List[Dict[str, Any]] = resources_raw.get("resources", [])

    links_raw = json.loads(links_path.read_text(encoding="utf-8"))
    links_by_name: Dict[str, Dict[str, Any]] = {
        (lnk.get("coursehub_name") or "").strip().lower(): lnk
        for lnk in links_raw.get("links", [])
        if lnk.get("coursehub_name")
    }

    fac_raw = json.loads(fac_path.read_text(encoding="utf-8"))
    fac_by_id: Dict[str, Dict[str, Any]] = {
        f["id"]: f for f in fac_raw.get("faculty", []) if f.get("id")
    }

    def resolve_inst(entry: Dict[str, Any], source_kind: str) -> Dict[str, Any]:
        name = (entry.get("name") or "").strip()
        lnk = links_by_name.get(name.lower())
        fid: Optional[str] = None
        if lnk and lnk.get("match_status") == "matched" and lnk.get("faculty_id"):
            fid = lnk["faculty_id"]
        fac_rec = fac_by_id.get(fid) if fid else None
        return {
            "coursehub_instructor_id": entry.get("id"),
            "name": name,
            "faculty": entry.get("faculty"),
            "faculty_id": fid,
            "faculty_name": fac_rec.get("name") if fac_rec else None,
            "designation": fac_rec.get("designation") if fac_rec else None,
            "source_kind": source_kind,
        }

    # Prioritize FCSE / FEE / FME lecture courses matched to GIKI Nexus first
    res_by_cid = {int(r["coursehub_course_id"]): r for r in resources if r.get("coursehub_course_id")}
    pending_resources = [r for r in resources if r.get("instructors_synced") is not True and r.get("coursehub_course_id")]
    pending_resources.sort(
        key=lambda r: (
            0 if r.get("faculty") in ("FCSE", "FEE", "FME") else 1,
            0 if r.get("nexus_course_code") else 1,
            1 if str(r.get("code") or "").endswith("L") else 0,
            int(r["coursehub_course_id"]),
        )
    )
    pending_ids = [int(r["coursehub_course_id"]) for r in pending_resources]

    already_ok = len(res_by_cid) - len(pending_ids)
    print(f"Already synced={already_ok}, fetching remaining {len(pending_ids)} offerings...", flush=True)

    failed_count = 0
    limits = httpx.Limits(max_keepalive_connections=4, max_connections=4)
    with httpx.Client(limits=limits, http2=False, follow_redirects=True) as client:
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = {pool.submit(fetch_one_course, client, cid): cid for cid in pending_ids}
            done = 0
            sample_err = None
            for fut in as_completed(futures):
                cid = futures[fut]
                fetched = fut.result()
                r = res_by_cid[cid]
                if fetched.get("ok"):
                    r["course_instructors"] = [
                        resolve_inst(i, "course_instructor")
                        for i in fetched.get("course_instructors", [])
                        if i.get("name")
                    ]
                    r["file_instructors"] = [
                        resolve_inst(i, "file_instructor")
                        for i in fetched.get("file_instructors", [])
                        if i.get("name")
                    ]
                    r["instructors_synced"] = True
                else:
                    failed_count += 1
                    if not sample_err:
                        sample_err = fetched.get("error")
                done += 1
                if done % 100 == 0 or done == len(pending_ids):
                    _write_outputs(resources_raw, resources, res_path, out_path, failed_count)
                    print(
                        f"  saved checkpoint {done}/{len(pending_ids)} "
                        f"(failed={failed_count}, last_err={sample_err})",
                        flush=True,
                    )

    summary = _write_outputs(resources_raw, resources, res_path, out_path, failed_count)
    meta = summary["meta"]
    print(
        f"Done! synced_total={meta['synced_offerings']}/{meta['total_offerings']}, "
        f"offerings_with_instructors={meta['offerings_with_instructors']}, "
        f"courses_with_course_instructors={meta['courses_with_course_instructors']}, "
        f"courses_with_file_instructors={meta['courses_with_file_instructors']}."
    )


if __name__ == "__main__":
    main()
