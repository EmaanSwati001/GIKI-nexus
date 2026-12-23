"""
Academic Data Repository for GIKI Nexus.
Safely loads, indexes, and provides fast in-memory access to all cleaned and validated
academic datasets (units, faculty, courses, publications, research areas, programs, etc.).
"""

import json
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any, Set

logger = logging.getLogger(__name__)


class AcademicRepository:
    """
    In-memory indexed repository for GIKI Nexus academic entities.
    Loads processed datasets once at startup and provides constant-time lookups and filters.
    """

    def __init__(self, data_dir: Path):
        self.data_dir = Path(data_dir)
        self.is_loaded: bool = False
        
        # Raw records containers
        self.units: List[Dict[str, Any]] = []
        self.faculty: List[Dict[str, Any]] = []
        self.courses: List[Dict[str, Any]] = []
        self.publications: List[Dict[str, Any]] = []
        self.research_areas: List[Dict[str, Any]] = []
        self.programs: List[Dict[str, Any]] = []
        self.other_personnel: List[Dict[str, Any]] = []
        self.coursehub_links: List[Dict[str, Any]] = []
        self.coursehub_resources: List[Dict[str, Any]] = []
        self.coursehub_course_instructors: Dict[str, Dict[str, Any]] = {}
        self.curation_queue: List[Dict[str, Any]] = []
        
        # Metadata containers
        self.metadata: Dict[str, Any] = {}

        # Primary dictionary indexes
        self._units_by_id: Dict[str, Dict[str, Any]] = {}
        self._faculty_by_id: Dict[str, Dict[str, Any]] = {}
        self._courses_by_code: Dict[str, Dict[str, Any]] = {}
        self._publications_by_id: Dict[str, Dict[str, Any]] = {}
        self._research_areas_by_id: Dict[str, Dict[str, Any]] = {}
        self._programs_by_id: Dict[str, Dict[str, Any]] = {}
        self._other_personnel_by_id: Dict[str, Dict[str, Any]] = {}
        self._coursehub_by_name: Dict[str, Dict[str, Any]] = {}
        self._coursehub_resources_by_id: Dict[str, Dict[str, Any]] = {}
        
        # Secondary inverted indexes for fast filtering
        self._faculty_by_unit: Dict[str, List[Dict[str, Any]]] = {}
        self._faculty_by_research_area: Dict[str, List[Dict[str, Any]]] = {}
        self._publications_by_faculty: Dict[str, List[Dict[str, Any]]] = {}
        self._courses_by_unit: Dict[str, List[Dict[str, Any]]] = {}
        self._courses_by_program: Dict[str, List[Dict[str, Any]]] = {}
        self._programs_by_unit: Dict[str, List[Dict[str, Any]]] = {}
        self._coursehub_resources_by_course: Dict[str, List[Dict[str, Any]]] = {}
        self._courses_by_faculty: Dict[str, List[Dict[str, Any]]] = {}
        self._domain_vocab: Set[str] = set()

    def _load_json_file(self, filename: str) -> Dict[str, Any]:
        """Safely read and parse a JSON dataset file."""
        file_path = self.data_dir / filename
        if not file_path.exists():
            raise FileNotFoundError(
                f"Required academic dataset file '{filename}' was not found in directory: {self.data_dir}"
            )
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except json.JSONDecodeError as e:
            raise ValueError(f"Malformed JSON in dataset file '{file_path}': {e}") from e

    def load_datasets(self) -> None:
        """
        Loads all verified processed datasets from disk and builds in-memory indexes.
        """
        logger.info(f"Loading academic datasets from {self.data_dir}")

        # 1. Units
        units_raw = self._load_json_file("units.json")
        self.units = units_raw.get("units", [])
        self._units_by_id = {u["id"]: u for u in self.units if "id" in u}

        # 2. Faculty
        faculty_raw = self._load_json_file("faculty.json")
        self.faculty = faculty_raw.get("faculty", [])
        self._faculty_by_id = {f["id"]: f for f in self.faculty if "id" in f}

        # 3. Courses (preserves exact case for elective placeholders like CS3XX/CS4xx)
        courses_raw = self._load_json_file("courses.json")
        raw_courses = courses_raw.get("courses", [])
        self.courses = []
        for c in raw_courses:
            rec = dict(c)
            # Ensure both title and name are present on every course
            if "name" in rec and "title" not in rec:
                rec["title"] = rec["name"]
            elif "title" in rec and "name" not in rec:
                rec["name"] = rec["title"]
            self.courses.append(rec)
        self._courses_by_code = {c["code"]: c for c in self.courses if "code" in c}
        self._courses_by_upper_code = {c["code"].upper(): c for c in self.courses if "code" in c}

        # 4. Publications
        pubs_raw = self._load_json_file("publications.json")
        raw_pubs = pubs_raw.get("publications", [])
        # Assign deterministic stable IDs for each publication in memory: pub_0001 ...
        self.publications = []
        self._publications_by_id = {}
        for idx, p in enumerate(raw_pubs, start=1):
            pub_record = dict(p)
            pub_id = f"pub_{idx:04d}"
            pub_record["id"] = pub_id
            self.publications.append(pub_record)
            self._publications_by_id[pub_id] = pub_record

        # 5. Research Areas
        areas_raw = self._load_json_file("research_areas.json")
        self.research_areas = areas_raw.get("research_areas", [])
        self._research_areas_by_id = {ra["id"]: ra for ra in self.research_areas if "id" in ra}

        # 6. Programs
        programs_raw = self._load_json_file("programs.json")
        self.programs = programs_raw.get("programs", [])
        self._programs_by_id = {prg["id"]: prg for prg in self.programs if "id" in prg}

        # 7. Other Personnel
        other_raw = self._load_json_file("other_personnel.json")
        self.other_personnel = other_raw.get("people", [])
        self._other_personnel_by_id = {op["id"]: op for op in self.other_personnel if "id" in op}

        # 8. CourseHub Instructor Links
        ch_raw = self._load_json_file("coursehub_instructor_links.json")
        self.coursehub_links = ch_raw.get("links", [])
        self._coursehub_by_name = {
            link["coursehub_name"].lower().strip(): link
            for link in self.coursehub_links
            if "coursehub_name" in link
        }

        # 9. Curation review queue (optional, if file present)
        try:
            review_raw = self._load_json_file("needs_review.json")
            self.curation_queue = review_raw.get("records", [])
        except (FileNotFoundError, ValueError):
            self.curation_queue = []

        # 10. CourseHub Course Resources snapshot (optional, if file present)
        try:
            ch_res_raw = self._load_json_file("coursehub_resources.json")
            self.coursehub_resources = ch_res_raw.get("resources", [])
        except (FileNotFoundError, ValueError):
            self.coursehub_resources = []
        self._coursehub_resources_by_id = {
            r["id"]: r for r in self.coursehub_resources if "id" in r
        }

        # 11. CourseHub Course Instructors snapshot (optional, if file present)
        try:
            ch_inst_raw = self._load_json_file("coursehub_course_instructors.json")
            self.coursehub_course_instructors = {
                k.upper(): v for k, v in (ch_inst_raw.get("by_course") or {}).items()
            }
        except (FileNotFoundError, ValueError):
            self.coursehub_course_instructors = {}

        # Build secondary inverted indexes for high-speed queries
        self._build_secondary_indexes()
        self.is_loaded = True
        logger.info(
            f"Successfully loaded and indexed {len(self.units)} units, "
            f"{len(self.faculty)} faculty, {len(self.courses)} courses, "
            f"{len(self.publications)} publications, {len(self.research_areas)} research areas, "
            f"{len(self.programs)} programs."
        )

    def _build_secondary_indexes(self) -> None:
        """Construct inverted indexes for fast one-to-many lookups."""
        self._faculty_by_unit.clear()
        self._faculty_by_research_area.clear()
        self._publications_by_faculty.clear()
        self._courses_by_unit.clear()
        self._courses_by_program.clear()
        self._programs_by_unit.clear()

        # Faculty by unit & research area
        for fac in self.faculty:
            for u in fac.get("units", []):
                self._faculty_by_unit.setdefault(u, []).append(fac)
            for ra_id in fac.get("research_area_ids", []):
                self._faculty_by_research_area.setdefault(ra_id, []).append(fac)

        # Publications by faculty
        for pub in self.publications:
            fid = pub.get("faculty_id")
            if fid:
                self._publications_by_faculty.setdefault(fid, []).append(pub)

        # Courses by unit & program
        for course in self.courses:
            unit = course.get("unit")
            if unit:
                self._courses_by_unit.setdefault(unit, []).append(course)
            for offering in course.get("offered_in", []):
                prog_id = offering.get("program_id")
                if prog_id:
                    self._courses_by_program.setdefault(prog_id, []).append(course)

        # Programs by unit
        for prog in self.programs:
            unit = prog.get("unit")
            if unit:
                self._programs_by_unit.setdefault(unit, []).append(prog)

        # CourseHub resources by linked GIKI Nexus course code and CourseHub code
        self._coursehub_resources_by_course.clear()
        for res in self.coursehub_resources:
            keys = set()
            if res.get("nexus_course_code"):
                keys.add(res["nexus_course_code"].upper())
            if res.get("code"):
                keys.add(res["code"].upper())
            if res.get("alt_code"):
                keys.add(res["alt_code"].upper())
            for k in keys:
                self._coursehub_resources_by_course.setdefault(k, []).append(res)

        # Courses taught by each faculty member (derived from CourseHub instructor links)
        self._courses_by_faculty.clear()
        fac_course_map: Dict[str, Dict[str, Dict[str, Any]]] = {}

        def _record_faculty_course(
            fid: str,
            course_code: str,
            course_name: str,
            source_kind: str,
            program_name: Optional[str],
            coursehub_url: Optional[str],
        ) -> None:
            if not fid or not course_code:
                return
            code_u = course_code.strip().upper().replace(" ", "")
            nexus_course = self.get_course(code_u)
            display_code = nexus_course["code"] if nexus_course else code_u
            display_name = (
                (nexus_course.get("name") or nexus_course.get("title")) if nexus_course else None
            ) or (course_name or display_code)
            unit_id = nexus_course.get("unit") if nexus_course else None
            credits = nexus_course.get("credits") if nexus_course else None

            bucket = fac_course_map.setdefault(fid, {})
            entry = bucket.get(display_code)
            if not entry:
                entry = {
                    "code": display_code,
                    "name": display_name,
                    "unit": unit_id,
                    "credits": credits,
                    "has_nexus_course": nexus_course is not None,
                    "source_kinds": [],
                    "programs": [],
                    "coursehub_url": coursehub_url,
                }
                bucket[display_code] = entry
            if source_kind and source_kind not in entry["source_kinds"]:
                entry["source_kinds"].append(source_kind)
            if program_name and program_name not in entry["programs"]:
                entry["programs"].append(program_name)
            if coursehub_url and not entry.get("coursehub_url"):
                entry["coursehub_url"] = coursehub_url

        if self.coursehub_course_instructors:
            for c_code, bucket in self.coursehub_course_instructors.items():
                c_name = bucket.get("course_name") or ""
                for inst in bucket.get("course_instructors") or []:
                    _record_faculty_course(
                        inst.get("faculty_id") or "",
                        bucket.get("course_code") or c_code,
                        c_name,
                        inst.get("source_kind") or "course_instructor",
                        inst.get("program_name"),
                        inst.get("coursehub_url"),
                    )
                for inst in bucket.get("file_instructors") or []:
                    _record_faculty_course(
                        inst.get("faculty_id") or "",
                        bucket.get("course_code") or c_code,
                        c_name,
                        inst.get("source_kind") or "file_instructor",
                        inst.get("program_name"),
                        inst.get("coursehub_url"),
                    )
        else:
            for r in self.coursehub_resources:
                c_code = r.get("nexus_course_code") or r.get("code") or ""
                c_name = r.get("name") or ""
                for inst in r.get("course_instructors") or []:
                    _record_faculty_course(
                        inst.get("faculty_id") or "",
                        c_code,
                        c_name,
                        "course_instructor",
                        r.get("program_name"),
                        r.get("coursehub_url"),
                    )
                for inst in r.get("file_instructors") or []:
                    _record_faculty_course(
                        inst.get("faculty_id") or "",
                        c_code,
                        c_name,
                        "file_instructor",
                        r.get("program_name"),
                        r.get("coursehub_url"),
                    )

        for fid, cmap in fac_course_map.items():
            # Sort: direct course_instructor entries first, then by course code
            entries = sorted(
                cmap.values(),
                key=lambda e: (0 if "course_instructor" in e["source_kinds"] else 1, e["code"]),
            )
            self._courses_by_faculty[fid] = entries

        # Lightweight domain vocabulary for typo correction (e.g. "softwarre" -> "software")
        import re as _re
        vocab: Set[str] = set()
        for c in self.courses:
            for w in _re.findall(r"[a-z]{4,}", (c.get("name") or "").lower()):
                vocab.add(w)
        for ra in self.research_areas:
            for w in _re.findall(r"[a-z]{4,}", (ra.get("label") or "").lower()):
                vocab.add(w)
        for f in self.faculty:
            for ri in f.get("research_interests") or []:
                for w in _re.findall(r"[a-z]{4,}", (ri or "").lower()):
                    vocab.add(w)
            for q in f.get("qualifications") or []:
                for w in _re.findall(r"[a-z]{4,}", (q or "").lower()):
                    vocab.add(w)
        self._domain_vocab = vocab

    # ---------------------------------------------------------------------
    # Academic Units
    # ---------------------------------------------------------------------
    def get_all_units(self) -> List[Dict[str, Any]]:
        return list(self.units)

    def get_unit(self, unit_id: str) -> Optional[Dict[str, Any]]:
        if not unit_id:
            return None
        return self._units_by_id.get(unit_id.strip().lower())

    @staticmethod
    def resolve_unit_codes(unit_query: str) -> List[str]:
        """Normalize unit abbreviations, aliases, and parent-child hierarchies."""
        if not unit_query:
            return []
        uq = unit_query.strip().lower()
        alias_map = {
            "ee": ["fee"],
            "fee": ["fee"],
            "electrical": ["fee"],
            "cs": ["fcse"],
            "fcse": ["fcse"],
            "cse": ["fcse"],
            "computer": ["fcse"],
            "me": ["fme"],
            "fme": ["fme"],
            "mechanical": ["fme"],
            "fmce": ["fmce", "dmse", "dche"],
            "dmse": ["dmse", "fmce"],
            "dche": ["dche", "fmce"],
            "materials": ["dmse", "fmce"],
            "chemical": ["dche", "fmce"],
            "che": ["dche", "fmce"],
            "dcve": ["dcve"],
            "civil": ["dcve"],
            "ce": ["dcve"],
            "cve": ["dcve"],
            "fbs": ["fbs"],
            "bs": ["fbs"],
            "basic sciences": ["fbs"],
            "basic": ["fbs"],
            "mgs": ["mgs"],
            "fms": ["mgs"],
            "mgmt": ["mgs"],
            "management": ["mgs"],
        }
        return alias_map.get(uq, [uq])

    # ---------------------------------------------------------------------
    # Faculty Members
    # ---------------------------------------------------------------------
    def get_all_faculty(
        self,
        unit: Optional[str] = None,
        research_area: Optional[str] = None,
        verified_only: bool = False,
    ) -> List[Dict[str, Any]]:
        results = self.faculty
        if unit:
            target_units = self.resolve_unit_codes(unit)
            results = [
                f for f in results
                if any(u.lower() in target_units for u in f.get("units", []))
            ]
        if research_area:
            ra_norm = research_area.strip().lower()
            results = [f for f in results if ra_norm in [r.lower() for r in f.get("research_area_ids", [])]]
        if verified_only:
            results = [f for f in results if f.get("verified") is True]
        return results

    def get_faculty(self, faculty_id: str) -> Optional[Dict[str, Any]]:
        if not faculty_id:
            return None
        return self._faculty_by_id.get(faculty_id.strip())

    def get_faculty_publications(self, faculty_id: str) -> List[Dict[str, Any]]:
        if not faculty_id:
            return []
        return self._publications_by_faculty.get(faculty_id.strip(), [])

    # ---------------------------------------------------------------------
    # Courses
    # ---------------------------------------------------------------------
    def get_all_courses(
        self,
        unit: Optional[str] = None,
        program_id: Optional[str] = None,
        is_lab: Optional[bool] = None,
    ) -> List[Dict[str, Any]]:
        results = self.courses
        if unit:
            uq = unit.strip().lower()
            target_units = self.resolve_unit_codes(unit)
            if uq in ["dmse", "materials"]:
                results = [
                    c for c in results
                    if c.get("unit") == "dmse"
                    or (c.get("unit") == "fmce" and c.get("code", "").upper().startswith("MM"))
                ]
            elif uq in ["dche", "chemical", "che"]:
                results = [
                    c for c in results
                    if c.get("unit") == "dche"
                    or (c.get("unit") == "fmce" and c.get("code", "").upper().startswith("CH"))
                ]
            else:
                results = [
                    c for c in results
                    if c.get("unit") and c["unit"].lower() in target_units
                ]
        if program_id:
            p_norm = program_id.strip().lower()
            results = [
                c for c in results
                if any(off.get("program_id", "").lower() == p_norm for off in c.get("offered_in", []))
            ]
        if is_lab is not None:
            results = [c for c in results if c.get("is_lab") == is_lab]
        return results

    def get_course(self, course_code: str) -> Optional[Dict[str, Any]]:
        if not course_code:
            return None
        code_str = course_code.strip()
        # 1. Exact case match (handles CS3XX/CS4xx distinct placeholders)
        if code_str in self._courses_by_code:
            return self._courses_by_code[code_str]
        # 2. Uppercase match
        upper_code = code_str.upper()
        if upper_code in self._courses_by_upper_code:
            return self._courses_by_upper_code[upper_code]
        # 3. Strip interior spaces fallback (e.g. 'CS 101' -> 'CS101')
        collapsed = code_str.replace(" ", "").upper()
        if collapsed in self._courses_by_upper_code:
            return self._courses_by_upper_code[collapsed]
        return None

    # ---------------------------------------------------------------------
    # Publications
    # ---------------------------------------------------------------------
    def get_all_publications(
        self,
        faculty_id: Optional[str] = None,
        pub_type: Optional[str] = None,
        year: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        results = self.publications
        if faculty_id:
            fid_norm = faculty_id.strip()
            results = [p for p in results if p.get("faculty_id") == fid_norm]
        if pub_type:
            pt_norm = pub_type.strip().lower()
            results = [p for p in results if p.get("type", "").lower() == pt_norm]
        if year is not None:
            results = [p for p in results if p.get("year") == year]
        return results

    def get_publication(self, publication_id: str) -> Optional[Dict[str, Any]]:
        if not publication_id:
            return None
        return self._publications_by_id.get(publication_id.strip())

    # ---------------------------------------------------------------------
    # Research Areas
    # ---------------------------------------------------------------------
    def get_all_research_areas(self, unit: Optional[str] = None) -> List[Dict[str, Any]]:
        results = self.research_areas
        if unit:
            u_norm = unit.strip().lower()
            results = [ra for ra in results if u_norm in [u.lower() for u in ra.get("units", [])]]
        return results

    def get_research_area(self, area_id: str) -> Optional[Dict[str, Any]]:
        if not area_id:
            return None
        return self._research_areas_by_id.get(area_id.strip().lower())

    # ---------------------------------------------------------------------
    # Programs
    # ---------------------------------------------------------------------
    def get_all_programs(self, unit: Optional[str] = None) -> List[Dict[str, Any]]:
        results = self.programs
        if unit:
            u_norm = unit.strip().lower()
            results = [prg for prg in results if prg.get("unit", "").lower() == u_norm]
        return results

    def get_program(self, program_id: str) -> Optional[Dict[str, Any]]:
        if not program_id:
            return None
        return self._programs_by_id.get(program_id.strip().lower())

    def get_program_curriculum(self, program_id: str) -> List[Dict[str, Any]]:
        """Return courses offered in the specified program, sorted by year and semester."""
        if not program_id:
            return []
        prog_norm = program_id.strip().lower()
        curriculum = []
        for course in self.courses:
            for off in course.get("offered_in", []):
                if off.get("program_id", "").lower() == prog_norm:
                    item = dict(course)
                    item["curriculum_placement"] = off
                    curriculum.append(item)
                    break
        
        # Sort by year, semester, course code
        curriculum.sort(
            key=lambda x: (
                x.get("curriculum_placement", {}).get("year") or 99,
                x.get("curriculum_placement", {}).get("semester") or 99,
                x.get("code", "")
            )
        )
        return curriculum

    # ---------------------------------------------------------------------
    # Other Personnel & CourseHub Links
    # ---------------------------------------------------------------------
    def get_all_other_personnel(self) -> List[Dict[str, Any]]:
        return list(self.other_personnel)

    def get_other_personnel(self, person_id: str) -> Optional[Dict[str, Any]]:
        if not person_id:
            return None
        return self._other_personnel_by_id.get(person_id.strip())

    def get_all_coursehub_links(self, match_status: Optional[str] = None) -> List[Dict[str, Any]]:
        results = self.coursehub_links
        if match_status:
            ms_norm = match_status.strip().lower()
            results = [lnk for lnk in results if lnk.get("match_status", "").lower() == ms_norm]
        return results

    def get_coursehub_link(self, instructor_name: str) -> Optional[Dict[str, Any]]:
        if not instructor_name:
            return None
        return self._coursehub_by_name.get(instructor_name.strip().lower())

    def get_all_coursehub_resources(self) -> List[Dict[str, Any]]:
        return list(self.coursehub_resources)

    def get_coursehub_resources_for_course(self, course_code: str) -> List[Dict[str, Any]]:
        if not course_code:
            return []
        key = course_code.strip().upper().replace(" ", "")
        return list(self._coursehub_resources_by_course.get(key, []))

    def get_faculty_courses(self, faculty_id: str) -> List[Dict[str, Any]]:
        """Return deduplicated courses taught by a faculty member (via CourseHub)."""
        if not faculty_id:
            return []
        return list(self._courses_by_faculty.get(faculty_id.strip(), []))

    def correct_term_typo(self, term: str) -> str:
        """
        Best-effort typo correction against the repository's academic vocabulary
        (e.g. 'softwarre' -> 'software', 'machne' -> 'machine').
        Only corrects single alphabetic words of length >= 5 that are not already known.
        """
        import difflib
        t = (term or "").strip().lower()
        if not t or " " in t or len(t) < 5 or not t.isalpha() or t in self._domain_vocab:
            return t
        matches = difflib.get_close_matches(t, self._domain_vocab, n=1, cutoff=0.80)
        return matches[0] if matches else t

    def get_course_instructors(self, course_code: str) -> Dict[str, List[Dict[str, Any]]]:
        """Return CourseHub course_instructors and file_instructors for a course code."""
        if not course_code:
            return {"course_instructors": [], "file_instructors": [], "all_instructors": []}
        key = course_code.strip().upper().replace(" ", "")
        bucket = self.coursehub_course_instructors.get(key)
        c_insts: List[Dict[str, Any]] = list(bucket.get("course_instructors", [])) if bucket else []
        f_insts: List[Dict[str, Any]] = list(bucket.get("file_instructors", [])) if bucket else []

        # Also harvest directly from coursehub_resources if by_course file wasn't loaded
        if not bucket:
            for r in self.get_coursehub_resources_for_course(key):
                for inst in r.get("course_instructors") or []:
                    c_insts.append({**inst, "program_name": r.get("program_name"), "coursehub_url": r.get("coursehub_url")})
                for inst in r.get("file_instructors") or []:
                    f_insts.append({**inst, "program_name": r.get("program_name"), "coursehub_url": r.get("coursehub_url")})

        # Deduplicate merged summary list by instructor identity, combining their programs
        merged: List[Dict[str, Any]] = []
        by_key: Dict[str, Dict[str, Any]] = {}
        for item in c_insts + f_insts:
            fid = (item.get("faculty_id") or "").strip().lower()
            name_clean = (item.get("faculty_name") or item.get("name") or "").strip().lower()
            dedup_key = f"id:{fid}" if fid else f"name:{name_clean}"
            prog = (item.get("program_name") or "").strip()
            existing = by_key.get(dedup_key)
            if existing:
                progs = existing.setdefault("programs", [])
                if prog and prog not in progs:
                    progs.append(prog)
                if not existing.get("designation") and item.get("designation"):
                    existing["designation"] = item["designation"]
                continue
            rec = dict(item)
            rec["programs"] = [prog] if prog else []
            by_key[dedup_key] = rec
            merged.append(rec)

        return {
            "course_instructors": c_insts,
            "file_instructors": f_insts,
            "all_instructors": merged,
        }

    def search_coursehub_resources(
        self,
        query: Optional[str] = None,
        faculty: Optional[str] = None,
        program_id: Optional[str] = None,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        """
        Search read-only CourseHub course resource links across ALL courses by topic,
        course code, syllabus description, common abbreviation, faculty, or program.
        """
        items = self.coursehub_resources
        if faculty and faculty.strip():
            f_clean = faculty.strip().lower()
            items = [
                r for r in items
                if (r.get("faculty") or "").lower() == f_clean
                or f_clean in (r.get("faculty_full_name") or "").lower()
            ]
        if program_id and program_id.strip():
            p_clean = program_id.strip().lower()
            items = [
                r for r in items
                if (r.get("nexus_program_id") or "").lower() == p_clean
                or p_clean in (r.get("program_name") or "").lower()
            ]

        if not query or not query.strip():
            return items[:limit]

        q_raw, tokens, phrases = self._extract_search_terms(query)

        scored: List[tuple] = []
        for r in items:
            code = (r.get("code") or "").lower()
            alt_code = (r.get("alt_code") or "").lower()
            nexus_code = (r.get("nexus_course_code") or "").lower()
            name = (r.get("name") or "").lower()
            prog_name = (r.get("program_name") or "").lower()
            linked_course = self.get_course(r.get("nexus_course_code") or "")
            syllabus = (linked_course.get("description") or "").lower() if linked_course else ""

            score = 0.0
            for t in phrases:
                if t in (code, alt_code, nexus_code):
                    score = max(score, 100.0)
                elif len(t) >= 3 and (t in code or t in alt_code or t in nexus_code):
                    score = max(score, 85.0)
                elif t == name:
                    score = max(score, 95.0)
                elif t in name:
                    score = max(score, 80.0)
                elif t in syllabus:
                    score = max(score, 52.0)
                elif t in prog_name:
                    score = max(score, 25.0)

            if tokens:
                title_hits = sum(
                    1 for tok in tokens
                    if tok in name or (tok.endswith("s") and len(tok) > 4 and tok[:-1] in name)
                )
                if title_hits == len(tokens):
                    score = max(score, 72.0)
                elif title_hits > 0:
                    score = max(score, 40.0 * (title_hits / len(tokens)))

                combined_text = f"{name} {syllabus}"
                combined_hits = sum(
                    1 for tok in tokens
                    if tok in combined_text or (tok.endswith("s") and len(tok) > 4 and tok[:-1] in combined_text)
                )
                if combined_hits == len(tokens):
                    score = max(score, 48.0)
                elif combined_hits > 0 and len(tokens) > 1:
                    score = max(score, 28.0 * (combined_hits / len(tokens)))

            if q_raw in (code, alt_code, nexus_code):
                score = 100.0

            if score > 0:
                scored.append((score, r))

        scored.sort(key=lambda pair: (-pair[0], pair[1].get("code", ""), pair[1].get("program_name", "")))
        return [pair[1] for pair in scored[:limit]]

    # ---------------------------------------------------------------------
    # General Search Across Academic Entities
    # ---------------------------------------------------------------------
    TOPIC_ACRONYMS: Dict[str, str] = {
        "nlp": "natural language processing",
        "ml": "machine learning",
        "dl": "deep learning",
        "cv": "computer vision",
        "ai": "artificial intelligence",
        "os": "operating systems",
        "dsa": "data structures",
        "dbms": "database",
        "db": "database",
        "sql": "database",
        "cn": "computer networks",
        "oop": "object oriented",
        "se": "software engineering",
        "toc": "theory of computation",
        "coa": "computer organization",
        "ca": "computer architecture",
        "llm": "large language",
        "iot": "internet of things",
        "pf": "programming fundamentals",
        "cfd": "computational fluid dynamics",
        "fem": "finite element",
        "fea": "finite element",
        "cad": "computer aided design",
        "cam": "computer aided manufacturing",
        "vlsi": "vlsi",
        "dsp": "digital signal processing",
        "fpga": "fpga",
        "dld": "digital logic",
        "ode": "differential equations",
        "pde": "partial differential",
        "hci": "human computer interaction",
        "scm": "supply chain",
        "erp": "enterprise resource",
    }

    SEARCH_STOPWORDS: Set[str] = {
        "a", "an", "and", "are", "about", "all", "any", "at", "can", "course",
        "courses", "do", "does", "find", "for", "from", "get", "give", "how",
        "i", "in", "is", "link", "links", "list", "me", "my", "need", "notes",
        "of", "on", "or", "paper", "papers", "past", "please", "related",
        "resource", "resources", "search", "show", "slides", "study", "tell",
        "the", "to", "want", "what", "where", "which", "who", "with",
    }

    @classmethod
    def _extract_search_terms(cls, query: str) -> tuple:
        """Return (raw_lower, meaningful_tokens, expanded_phrases)."""
        import re
        q_raw = (query or "").strip().lower()
        tokens = [
            t for t in re.findall(r"[a-z0-9]{2,}", q_raw)
            if t not in cls.SEARCH_STOPWORDS
        ]
        if not tokens:
            tokens = re.findall(r"[a-z0-9]{2,}", q_raw)
        phrases = []
        if tokens:
            phrases.append(" ".join(tokens))
        for t in tokens:
            if t in cls.TOPIC_ACRONYMS:
                phrases.append(cls.TOPIC_ACRONYMS[t])
            if t.endswith("s") and len(t) > 4:
                phrases.append(t[:-1])
        if q_raw and q_raw not in phrases:
            phrases.append(q_raw)
        return q_raw, tokens, list(dict.fromkeys(phrases))

    def search_academic(self, query: str, limit: int = 20) -> List[Dict[str, Any]]:
        """
        Multi-entity text search across courses, faculty, research areas, and units.
        Returns rank-sorted list of matching items with entity_type and match explanation.
        """
        if not query or not query.strip():
            return []

        q, tokens, phrases = self._extract_search_terms(query)
        results: List[Dict[str, Any]] = []

        # 1. Match Courses (code or name or description)
        for c in self.courses:
            code = c.get("code", "").lower()
            name = (c.get("name") or "").lower()
            desc = (c.get("description") or "").lower()

            score = 0
            if q == code:
                score = 100
            elif q in code:
                score = 80
            elif any(p == name for p in phrases):
                score = 90
            elif any(p in name for p in phrases):
                score = 65
            elif tokens and all(t in name or (t.endswith("s") and len(t) > 4 and t[:-1] in name) for t in tokens):
                score = 55
            elif any(p in desc for p in phrases):
                score = 40
            elif tokens and sum(1 for t in tokens if t in desc or t in name) == len(tokens):
                score = 35

            if score > 0:
                results.append({
                    "entity_type": "course",
                    "id": c.get("code"),
                    "title": f"{c.get('code')}: {c.get('name') or 'Course'}",
                    "subtitle": f"Unit: {c.get('unit', '').upper()} | Credits: {c.get('credits', 'N/A')}",
                    "score": score,
                    "data": c,
                })

        # 2. Match Faculty (name, designation, research interests/summary, qualifications, courses taught)
        for f in self.faculty:
            fid = f.get("id", "")
            fid_low = fid.lower()
            name = (f.get("name") or "").lower()
            desig = (f.get("preferred_designation") or f.get("designation") or "").lower()
            interests = " ".join(f.get("research_interests", [])).lower()
            summary = (f.get("research_summary") or "").lower()
            quals = " ".join(f.get("qualifications") or []).lower()
            taught = self.get_faculty_courses(fid)
            taught_text = " ".join(f"{c.get('code', '')} {c.get('name', '')}" for c in taught).lower()

            score = 0
            if q == fid_low or q == name:
                score = 100
            elif q in name:
                score = 85
            elif any(p in taught_text for p in phrases if len(p) >= 3):
                score = 72
            elif q in desig:
                score = 50
            elif any(p in interests for p in phrases if len(p) >= 3):
                score = 65
            elif any(p in summary for p in phrases if len(p) >= 3):
                score = 50
            elif any(p in quals for p in phrases if len(p) >= 3):
                score = 45
            elif tokens and len(tokens) > 1:
                combined = f"{interests} {summary} {quals} {taught_text}"
                if all(t in combined for t in tokens):
                    score = 55

            if score > 0:
                results.append({
                    "entity_type": "faculty",
                    "id": f.get("id"),
                    "title": f.get("name"),
                    "subtitle": f"{f.get('preferred_designation') or f.get('designation') or 'Faculty'} ({', '.join(u.upper() for u in f.get('units', []))})",
                    "score": score,
                    "data": f,
                })

        # 3. Match Research Areas (label, aliases)
        for ra in self.research_areas:
            label = ra.get("label", "").lower()
            aliases = " ".join(ra.get("aliases", [])).lower()
            
            score = 0
            if q == label:
                score = 95
            elif q in label:
                score = 75
            elif q in aliases:
                score = 50

            if score > 0:
                results.append({
                    "entity_type": "research_area",
                    "id": ra.get("id"),
                    "title": ra.get("label"),
                    "subtitle": f"{ra.get('faculty_count', 0)} faculty members | Units: {', '.join(u.upper() for u in ra.get('units', []))}",
                    "score": score,
                    "data": ra,
                })

        # 4. Match Academic Units (short, name)
        for u in self.units:
            short = u.get("short", "").lower()
            name = u.get("name", "").lower()
            uid = u.get("id", "").lower()
            
            score = 0
            if q == short or q == uid:
                score = 95
            elif q in short or q in name:
                score = 70

            if score > 0:
                results.append({
                    "entity_type": "unit",
                    "id": u.get("id"),
                    "title": f"{u.get('short')}: {u.get('name')}",
                    "subtitle": f"Classification: {u.get('type')}",
                    "score": score,
                    "data": u,
                })

        # Sort by score descending and return top matches
        results.sort(key=lambda x: x["score"], reverse=True)
        return results[:limit]
