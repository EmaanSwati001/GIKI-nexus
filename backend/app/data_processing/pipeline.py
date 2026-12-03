"""
Data processing pipeline orchestrator for GIKI Nexus.
Reads raw data from data/raw/, validates, cleans, deduplicates,
and saves standardized outputs to data/processed/.
Leaves raw input files strictly untouched.
"""

import hashlib
import json
import logging
from pathlib import Path
from collections import Counter
from typing import Dict, Any, Optional

from .validator import (
    ValidationReport,
    validate_units,
    validate_faculty,
    validate_courses,
    validate_publications,
    validate_research_areas,
    validate_programs,
)
from .supplement import apply_supplement, load_supplement
from .entities import (
    process_units,
    process_faculty,
    process_courses,
    process_publications,
    process_research_areas,
    process_programs,
    process_other_personnel,
    process_coursehub_links,
    process_coursehub_resources,
    build_curation_queue,
)

logger = logging.getLogger(__name__)


def source_fingerprint(raw_dir: Path) -> str:
    """Hash of the source JSON files (and the supplement) a build was made from."""
    from backend.app.core.config import settings, REQUIRED_DATASET_FILES

    digest = hashlib.sha256()
    paths = [Path(raw_dir) / name for name in REQUIRED_DATASET_FILES]
    paths += [Path(raw_dir) / "supplement.json", settings.SEED_DATASET_DIR / "supplement.json"]
    for path in paths:
        if path.is_file():
            digest.update(path.name.encode())
            digest.update(path.read_bytes())
    return digest.hexdigest()[:16]


class DataPipeline:
    def __init__(self, raw_dir: Path, processed_dir: Path):
        self.raw_dir = Path(raw_dir)
        self.processed_dir = Path(processed_dir)

    def load_json(self, filename: str) -> Any:
        path = self.raw_dir / filename
        if not path.exists():
            raise FileNotFoundError(f"Raw file not found: {path}")
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    def save_json(self, filename: str, data: Any) -> None:
        self.processed_dir.mkdir(parents=True, exist_ok=True)
        path = self.processed_dir / filename
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def run(self) -> Dict[str, Any]:
        """
        Execute full data cleaning, normalization, and validation pipeline.
        """
        logger.info(f"Running pipeline with raw_dir={self.raw_dir}, processed_dir={self.processed_dir}")

        # 1. Load raw inputs
        raw_units_data = self.load_json("units.json")
        raw_faculty_data = self.load_json("faculty.json")
        raw_courses_data = self.load_json("courses.json")
        raw_pubs_data = self.load_json("publications.json")
        raw_areas_data = self.load_json("research_areas.json")
        raw_programs_data = self.load_json("programs.json")
        raw_other_data = self.load_json("other_personnel.json")
        raw_ch_data = self.load_json("coursehub_instructor_links.json")

        raw_units = raw_units_data.get("units", [])
        raw_faculty = raw_faculty_data.get("faculty", [])
        raw_courses = raw_courses_data.get("courses", [])
        raw_pubs = raw_pubs_data.get("publications", [])
        raw_areas = raw_areas_data.get("research_areas", [])
        raw_programs = raw_programs_data.get("programs", [])
        raw_other = raw_other_data.get("people", [])
        raw_ch_links = raw_ch_data.get("links", [])

        # 1b. Fill gaps from the website/prospectus supplement (never overwrites)
        from backend.app.core.config import settings
        supplement = load_supplement(
            self.raw_dir / "supplement.json", settings.SEED_DATASET_DIR / "supplement.json"
        )
        supplement_stats = apply_supplement(supplement, raw_units, raw_courses, raw_programs, raw_pubs)

        # 2. Process Units
        units = process_units(raw_units)
        valid_unit_ids = {u["id"] for u in units if u.get("id")}

        # 3. Process Faculty
        faculty, faculty_stats = process_faculty(raw_faculty, valid_unit_ids)
        valid_faculty_ids = {f["id"] for f in faculty if f.get("id")}

        # 4. Process Courses
        courses, courses_stats = process_courses(raw_courses, valid_unit_ids)

        # 5. Process Publications (intra-author deduplication)
        publications, pub_stats = process_publications(raw_pubs)

        # 6. Process Research Areas (ID collision resolution and label cleanup)
        research_areas, area_stats = process_research_areas(raw_areas)

        # 7. Process Programs
        programs = process_programs(raw_programs)

        # 8. Process Other Personnel
        other_personnel = process_other_personnel(raw_other)

        # 9. Process CourseHub Links
        coursehub_links, ch_stats = process_coursehub_links(raw_ch_links, valid_faculty_ids)

        # 9b. Process CourseHub Course Resource Snapshot (optional in raw_dir, fallback to SEED_DATASET_DIR)
        raw_resources_list: list = []
        ch_res_path = self.raw_dir / "coursehub_resources.json"
        if not ch_res_path.exists():
            from backend.app.core.config import settings
            seed_res_path = settings.SEED_DATASET_DIR / "coursehub_resources.json"
            if seed_res_path.exists():
                ch_res_path = seed_res_path
        if ch_res_path.exists():
            with open(ch_res_path, "r", encoding="utf-8") as f:
                raw_resources_list = json.load(f).get("resources", [])

        valid_course_codes = {c["code"] for c in courses if c.get("code")}
        valid_program_ids = {p["id"] for p in programs if p.get("id")}
        coursehub_resources, ch_res_stats = process_coursehub_resources(
            raw_resources_list, valid_course_codes, valid_program_ids
        )

        # 10. Build Review Queue
        review_queue = build_curation_queue(faculty, courses, coursehub_links)
        queue_by_status = Counter(q["resolution_status"] for q in review_queue)
        queue_by_category = Counter(q["category"] for q in review_queue)

        # 11. Run Validations on Cleaned Data
        report = ValidationReport()
        validate_units(units, report)
        validate_faculty(faculty, valid_unit_ids, report)
        validate_courses(courses, valid_unit_ids, report)
        validate_publications(publications, valid_faculty_ids, report)
        validate_research_areas(research_areas, valid_faculty_ids, report)
        validate_programs(programs, valid_unit_ids, report)

        # 12. Save cleaned outputs to processed_dir
        meta = {
            "pipeline_version": "1.0.0",
            "source_raw_dir": str(self.raw_dir),
            "generated_from": [
                "GIKI Official Website (giki.edu.pk)",
                "GIKI Undergraduate Prospectus 2025",
                "GIKI Course Hub Snapshot",
            ],
            "source_fingerprint": source_fingerprint(self.raw_dir),
        }

        self.save_json("units.json", {"meta": meta, "count": len(units), "units": units})
        self.save_json("faculty.json", {"meta": meta, "count": len(faculty), "faculty": faculty})
        self.save_json("courses.json", {"meta": meta, "count": len(courses), "courses": courses})
        self.save_json(
            "publications.json",
            {
                "meta": {
                    **meta,
                    "note": f"Cleaned citations with {pub_stats['duplicates_removed']} intra-author duplicates removed.",
                },
                "count": len(publications),
                "publications": publications,
            },
        )
        self.save_json(
            "research_areas.json",
            {
                "meta": {
                    **meta,
                    "note": f"Deduplicated research areas ({area_stats['id_collisions_resolved']} collisions resolved).",
                },
                "count": len(research_areas),
                "research_areas": research_areas,
            },
        )
        self.save_json("programs.json", {"meta": meta, "count": len(programs), "programs": programs})
        self.save_json(
            "other_personnel.json",
            {
                "meta": meta,
                "count": len(other_personnel),
                "people": other_personnel,
            },
        )
        self.save_json(
            "coursehub_instructor_links.json",
            {
                "meta": meta,
                "count": len(coursehub_links),
                "links": coursehub_links,
            },
        )
        self.save_json(
            "coursehub_resources.json",
            {
                "meta": {
                    **meta,
                    "website_url": "https://www.gikicoursehub.app",
                    "read_only": True,
                },
                "count": len(coursehub_resources),
                "matched_count": ch_res_stats["matched"],
                "resources": coursehub_resources,
            },
        )
        # Preserve optional CourseHub course-to-instructor mapping snapshot if present
        ch_inst_path = self.raw_dir / "coursehub_course_instructors.json"
        if not ch_inst_path.exists():
            ch_inst_path = settings.SEED_DATASET_DIR / "coursehub_course_instructors.json"
        if ch_inst_path.exists():
            with open(ch_inst_path, "r", encoding="utf-8") as f:
                self.save_json("coursehub_course_instructors.json", json.load(f))
        self.save_json(
            "needs_review.json",
            {
                "meta": meta,
                "count": len(review_queue),
                "records": review_queue,
            },
        )

        pipeline_summary = {
            "meta": meta,
            "counts": {
                "units": len(units),
                "faculty": len(faculty),
                "courses": len(courses),
                "publications": len(publications),
                "research_areas": len(research_areas),
                "programs": len(programs),
                "other_personnel": len(other_personnel),
                "coursehub_instructor_links": len(coursehub_links),
                "coursehub_resources": len(coursehub_resources),
                "review_queue_items": len(review_queue),
            },
            "statistics": {
                "supplement": supplement_stats,
                "faculty": faculty_stats,
                "courses": courses_stats,
                "publications": pub_stats,
                "research_areas": area_stats,
                "instructor_links": ch_stats,
                "curation_queue": {
                    "by_status": dict(queue_by_status),
                    "by_category": dict(queue_by_category),
                },
            },
            "validation": report.to_dict(),
        }

        self.save_json("processing_report.json", pipeline_summary)
        return pipeline_summary


def ensure_processed_datasets(
    processed_dir: Optional[Path] = None,
    source_dir: Optional[Path] = None,
) -> bool:
    """
    Ensure processed datasets exist in `processed_dir`.
    If missing on a fresh clone, automatically executes DataPipeline from the
    tracked repository seed dataset (or `source_dir` if provided).
    Returns True if the pipeline was executed, False if processed data was already present.
    """
    from backend.app.core.config import settings, has_required_datasets

    target_dir = Path(processed_dir) if processed_dir else settings.PROCESSED_DATA_DIR
    resolved_source = Path(source_dir) if source_dir else settings.resolve_source_data_dir()
    if has_required_datasets(target_dir):
        # Rebuild when the source data (e.g. the supplement) changed since the last run
        report_path = target_dir / "processing_report.json"
        try:
            with open(report_path, "r", encoding="utf-8") as f:
                built_from = json.load(f).get("meta", {}).get("source_fingerprint")
        except (OSError, ValueError):
            built_from = None
        if built_from and built_from == source_fingerprint(resolved_source):
            return False
        logger.info("Source datasets changed since last build — rebuilding %s", target_dir)
        DataPipeline(raw_dir=resolved_source, processed_dir=target_dir).run()
        return True

    if not has_required_datasets(resolved_source):
        raise FileNotFoundError(
            f"Cannot bootstrap processed datasets: neither {target_dir} nor {resolved_source} "
            "contains the required dataset JSON files."
        )

    logger.info(
        "Processed datasets missing in %s — bootstrapping from %s...",
        target_dir,
        resolved_source,
    )
    DataPipeline(raw_dir=resolved_source, processed_dir=target_dir).run()
    return True
