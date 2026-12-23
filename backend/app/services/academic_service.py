"""
Academic Service for GIKI Nexus.
Coordinates the AcademicRepository and AcademicGraphService to provide
business logic, multi-faceted filtering, and enriched responses for the REST API.
"""

import logging
from typing import Dict, List, Optional, Any

from backend.app.database.academic_repository import AcademicRepository
from backend.app.graph.service import AcademicGraphService

logger = logging.getLogger(__name__)


class AcademicService:
    """
    Core service coordinating data retrieval, relationship exploration,
    and search across all GIKI academic entities.
    """

    def __init__(self, repo: AcademicRepository, graph_service: AcademicGraphService):
        self.repo = repo
        self.graph = graph_service

    # ---------------------------------------------------------------------
    # Academic Units
    # ---------------------------------------------------------------------
    def get_units(self) -> List[Dict[str, Any]]:
        """Return all academic units with member counts and sub-departments."""
        units = self.repo.get_all_units()
        enriched = []
        for u in units:
            item = dict(u)
            uid = u.get("id")
            # Calculate faculty count
            fac_in_unit = self.repo.get_all_faculty(unit=uid)
            item["faculty_count"] = len(fac_in_unit)
            # Find sub-departments
            sub_depts = [
                d.get("id") for d in units
                if d.get("parent") == uid and d.get("id") != uid
            ]
            item["sub_departments"] = sub_depts
            enriched.append(item)
        return enriched

    def get_unit(self, unit_id: str) -> Optional[Dict[str, Any]]:
        """Return single unit details with faculty members and degree programs."""
        u = self.repo.get_unit(unit_id)
        if not u:
            return None
        item = dict(u)
        uid = u.get("id")
        item["faculty"] = [
            {
                "id": f.get("id"),
                "name": f.get("name"),
                "designation": f.get("preferred_designation") or f.get("designation"),
                "verified": f.get("verified"),
            }
            for f in self.repo.get_all_faculty(unit=uid)
        ]
        item["programs"] = [
            {"id": p.get("id"), "name": p.get("name")}
            for p in self.repo.get_all_programs(unit=uid)
        ]
        return item

    # ---------------------------------------------------------------------
    # Faculty Members
    # ---------------------------------------------------------------------
    def get_faculty_list(
        self,
        unit: Optional[str] = None,
        research_area: Optional[str] = None,
        verified_only: bool = False,
        search: Optional[str] = None,
        skip: int = 0,
        limit: int = 50,
    ) -> Dict[str, Any]:
        """Return paginated faculty members with optional filtering."""
        all_fac = self.repo.get_all_faculty(
            unit=unit,
            research_area=research_area,
            verified_only=verified_only,
        )

        if search and search.strip():
            q = search.strip().lower()
            all_fac = [
                f for f in all_fac
                if q in f.get("name", "").lower()
                or q in (f.get("preferred_designation") or f.get("designation") or "").lower()
                or any(q in ra.lower() for ra in f.get("research_interests", []))
                or any(q in u.lower() for u in f.get("units", []))
            ]

        # Place complete/richer faculty profiles first and incomplete ones at the very end
        def _completeness_key(f: Dict[str, Any]):
            fid = f.get("id", "")
            has_research = bool(f.get("research_interests") or f.get("research_summary"))
            has_quals = bool(f.get("qualifications"))
            has_pubs = bool(self.repo.get_faculty_publications(fid))
            has_courses = bool(self.repo.get_faculty_courses(fid))
            score = (
                (4 if has_research else 0)
                + (2 if has_pubs else 0)
                + (2 if has_courses else 0)
                + (1 if has_quals else 0)
                + (1 if f.get("verified") else 0)
            )
            return (-score, (f.get("name") or "").lower())

        all_fac = sorted(all_fac, key=_completeness_key)

        total = len(all_fac)
        paginated = all_fac[skip : skip + limit]

        return {
            "total": total,
            "skip": skip,
            "limit": limit,
            "items": paginated,
        }

    def get_faculty_member(self, faculty_id: str) -> Optional[Dict[str, Any]]:
        """Return single faculty member details enriched with graph relationships and courses taught."""
        fac = self.repo.get_faculty(faculty_id)
        if not fac:
            return None
        item = dict(fac)
        # Enrich with graph relationships and CourseHub courses taught
        rels = self.graph.get_faculty_relationships(faculty_id)
        item["graph_relationships"] = rels
        item["courses_taught"] = self.repo.get_faculty_courses(faculty_id)
        return item

    def get_faculty_courses(self, faculty_id: str) -> List[Dict[str, Any]]:
        """Return courses taught by a specific faculty member (via CourseHub)."""
        return self.repo.get_faculty_courses(faculty_id)

    def get_faculty_publications(self, faculty_id: str) -> List[Dict[str, Any]]:
        """Return all publications for a specific faculty member."""
        return self.repo.get_faculty_publications(faculty_id)

    def get_faculty_research_areas(self, faculty_id: str) -> List[Dict[str, Any]]:
        """Return research areas linked to a faculty member."""
        return self.graph.get_faculty_research_areas(faculty_id)

    # ---------------------------------------------------------------------
    # Courses
    # ---------------------------------------------------------------------
    def get_courses_list(
        self,
        unit: Optional[str] = None,
        program_id: Optional[str] = None,
        is_lab: Optional[bool] = None,
        search: Optional[str] = None,
        skip: int = 0,
        limit: int = 50,
        level: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Return paginated course catalog with filters."""
        all_courses = self.repo.get_all_courses(
            unit=unit,
            program_id=program_id,
            is_lab=is_lab,
        )
        if level:
            all_courses = [c for c in all_courses if (c.get("level") or "undergraduate") == level]

        if search and search.strip():
            q = search.strip().lower()
            all_courses = [
                c for c in all_courses
                if q in c.get("code", "").lower()
                or q in (c.get("name") or "").lower()
                or q in (c.get("title") or "").lower()
                or q in (c.get("description") or "").lower()
                or (c.get("unit") and q in c["unit"].lower())
            ]

        total = len(all_courses)
        paginated = all_courses[skip : skip + limit]

        return {
            "total": total,
            "skip": skip,
            "limit": limit,
            "items": paginated,
        }

    def get_course(self, course_code: str) -> Optional[Dict[str, Any]]:
        """Return single course details."""
        return self.repo.get_course(course_code)

    def get_course_prerequisites(self, course_code: str) -> Dict[str, Any]:
        """Return full prerequisite graph breakdown for a course."""
        return self.graph.get_course_prerequisites(course_code)

    def get_course_related_entities(self, course_code: str) -> Dict[str, Any]:
        """Return all entities connected to this course (unit, programs, prereqs, CourseHub instructors, related faculty)."""
        related = self.graph.get_course_relationships(course_code)
        if related.get("found"):
            inst_data = self.repo.get_course_instructors(course_code)
            related["coursehub_instructors"] = inst_data
            # Also find department faculty whose research/qualifications match this course topic
            course = self.repo.get_course(course_code) or {}
            related["related_faculty"] = self._find_related_faculty_for_course(course, inst_data)
        return related

    def _find_related_faculty_for_course(
        self,
        course: Dict[str, Any],
        inst_data: Dict[str, Any],
        limit: int = 6,
    ) -> List[Dict[str, Any]]:
        """Rank faculty whose research interests or qualifications match the course title/topic."""
        import re

        title = (course.get("name") or course.get("title") or "").lower()
        unit = (course.get("unit") or "").lower()
        if not title:
            return []

        stop = {
            "introduction", "intro", "fundamentals", "basic", "basics", "advanced",
            "applied", "principles", "concepts", "engineering", "science", "sciences",
            "system", "systems", "analysis", "design", "lab", "laboratory", "methods",
            "theory", "topics", "special", "project", "seminar", "techniques", "and",
            "for", "the", "with", "into", "from", "iii", "ii",
        }
        tokens = [
            w for w in re.findall(r"[a-z]{3,}", title)
            if w not in stop
        ]
        # Strip trailing "lab" if comparing lecture/lab titles
        clean_title = re.sub(r"\s+lab\s*$", "", title).strip()
        existing_fids = {
            i.get("faculty_id")
            for i in (inst_data.get("all_instructors") or [])
            if i.get("faculty_id")
        }

        scored: List[tuple] = []
        for f in self.repo.faculty:
            fid = f.get("id") or ""
            if fid in existing_fids:
                continue
            interests = " | ".join(f.get("research_interests") or []).lower()
            summary = (f.get("research_summary") or "").lower()
            quals = " | ".join(f.get("qualifications") or []).lower()
            f_units = [u.lower() for u in (f.get("units") or [])]

            score = 0
            if clean_title and len(clean_title) >= 6:
                if clean_title in interests:
                    score += 12
                elif clean_title in summary:
                    score += 8
                elif clean_title in quals:
                    score += 6
            for t in tokens:
                pat = rf"\b{re.escape(t)}s?\b"
                if re.search(pat, interests):
                    score += 4
                elif re.search(pat, summary):
                    score += 2
                elif re.search(pat, quals):
                    score += 2
            if score > 0 and unit and unit in f_units:
                score += 3  # Prefer same department
            if score >= 4:
                scored.append((score, bool(f.get("verified")), f))

        scored.sort(key=lambda x: (-x[0], -int(x[1]), (x[2].get("name") or "").lower()))
        results: List[Dict[str, Any]] = []
        for _, _, f in scored[:limit]:
            results.append({
                "id": f.get("id"),
                "name": f.get("name"),
                "designation": f.get("preferred_designation") or f.get("designation"),
                "units": f.get("units") or [],
                "email": f.get("email"),
                "research_interests": (f.get("research_interests") or [])[:4],
            })
        return results

    # ---------------------------------------------------------------------
    # Research Areas
    # ---------------------------------------------------------------------
    def get_research_areas(
        self,
        unit: Optional[str] = None,
        search: Optional[str] = None,
        skip: int = 0,
        limit: int = 50,
    ) -> Dict[str, Any]:
        """Return paginated research areas."""
        all_areas = self.repo.get_all_research_areas(unit=unit)

        if search and search.strip():
            q = search.strip().lower()
            all_areas = [
                ra for ra in all_areas
                if q in ra.get("label", "").lower()
                or any(q in alias.lower() for alias in ra.get("aliases", []))
            ]

        total = len(all_areas)
        paginated = [
            {**ra, "name": ra.get("name") or ra.get("label", ra.get("id", ""))}
            for ra in all_areas[skip : skip + limit]
        ]

        return {
            "total": total,
            "skip": skip,
            "limit": limit,
            "items": paginated,
        }

    def get_research_area(self, area_id: str) -> Optional[Dict[str, Any]]:
        """Return research area details with linked faculty members."""
        ra = self.repo.get_research_area(area_id)
        if not ra:
            return None
        item = dict(ra)
        item["faculty_members"] = self.graph.get_research_area_faculty(area_id)
        return item

    def get_research_area_faculty(self, area_id: str) -> List[Dict[str, Any]]:
        """Return faculty members in this research area."""
        return self.graph.get_research_area_faculty(area_id)

    # ---------------------------------------------------------------------
    # Publications
    # ---------------------------------------------------------------------
    def get_publications_list(
        self,
        faculty_id: Optional[str] = None,
        pub_type: Optional[str] = None,
        year: Optional[int] = None,
        search: Optional[str] = None,
        skip: int = 0,
        limit: int = 50,
    ) -> Dict[str, Any]:
        """Return paginated publications with filters."""
        all_pubs = self.repo.get_all_publications(
            faculty_id=faculty_id,
            pub_type=pub_type,
            year=year,
        )

        if search and search.strip():
            q = search.strip().lower()
            all_pubs = [
                p for p in all_pubs
                if q in p.get("citation", "").lower()
                or (p.get("doi") and q in p["doi"].lower())
            ]

        total = len(all_pubs)
        paginated = all_pubs[skip : skip + limit]

        return {
            "total": total,
            "skip": skip,
            "limit": limit,
            "items": paginated,
        }

    def get_publication(self, pub_id: str) -> Optional[Dict[str, Any]]:
        """Return single publication by ID."""
        return self.repo.get_publication(pub_id)

    # ---------------------------------------------------------------------
    # Programs & Curriculum
    # ---------------------------------------------------------------------
    @staticmethod
    def _program_level_fields(p: Dict[str, Any]) -> Dict[str, Any]:
        """Degree level from the data; duration only where the sources state it (BS = 4 years)."""
        level = p.get("level") or p.get("degree_level") or "BS"
        return {
            "degree_level": level,
            "duration_years": p.get("duration_years") or (4 if level == "BS" else None),
        }

    def get_programs(self, unit: Optional[str] = None) -> List[Dict[str, Any]]:
        """Return all degree programs with course counts, unit details, and duration."""
        programs = self.repo.get_all_programs(unit=unit)
        result = []
        for p in programs:
            pid = p.get("id")
            unit_id = p.get("unit_id") or p.get("unit")
            unit_obj = self.repo.get_unit(unit_id) if unit_id else None
            curriculum = self.repo.get_program_curriculum(pid)
            result.append({
                **p,
                "unit_id": unit_id,
                "unit_name": unit_obj.get("name") if unit_obj else (p.get("faculty") or unit_id),
                "code": p.get("code") or p.get("name", p.get("id", "")).upper(),
                **self._program_level_fields(p),
                "course_count": len(curriculum),
            })
        return result

    def get_program(self, program_id: str) -> Optional[Dict[str, Any]]:
        """Return single degree program details with enriched metadata."""
        p = self.repo.get_program(program_id)
        if not p:
            return None
        unit_id = p.get("unit_id") or p.get("unit")
        unit_obj = self.repo.get_unit(unit_id) if unit_id else None
        curriculum = self.repo.get_program_curriculum(program_id)
        return {
            **p,
            "unit_id": unit_id,
            "unit_name": unit_obj.get("name") if unit_obj else (p.get("faculty") or unit_id),
            "code": p.get("code") or p.get("name", p.get("id", "")).upper(),
            **self._program_level_fields(p),
            "course_count": len(curriculum),
        }

    def get_program_curriculum(self, program_id: str) -> Dict[str, Any]:
        """Return curriculum courses cleanly organized semester by semester (Semesters 1-8)."""
        prg = self.get_program(program_id)
        if not prg:
            return {
                "found": False,
                "program_id": program_id,
                "semesters": {},
                "total_courses": 0,
                "total_semesters": 0,
            }

        curriculum = self.repo.get_program_curriculum(program_id)

        semester_labels = {
            1: "Semester 1 (Freshman - Fall)",
            2: "Semester 2 (Freshman - Spring)",
            3: "Semester 3 (Sophomore - Fall)",
            4: "Semester 4 (Sophomore - Spring)",
            5: "Semester 5 (Junior - Fall)",
            6: "Semester 6 (Junior - Spring)",
            7: "Semester 7 (Senior - Fall)",
            8: "Semester 8 (Senior - Spring)",
        }

        # Initialize semesters dictionary in order
        semesters_dict: Dict[str, List[Dict[str, Any]]] = {
            label: [] for label in semester_labels.values()
        }

        formatted_courses = []
        for c in curriculum:
            placement = c.get("curriculum_placement", {})
            sem_num = placement.get("semester")

            cr = c.get("credit_hours")
            is_lab = bool(c.get("is_lab")) or (str(c.get("code", "")).endswith("L"))
            cr_display = f"{cr} Cr" if cr is not None else ("1 Cr (Lab)" if is_lab else "")

            title = c.get("title") or c.get("name") or c.get("code")
            name = c.get("name") or c.get("title") or c.get("code")

            prereqs = c.get("prerequisites") or []
            clean_prereqs = []
            for pre in prereqs:
                if isinstance(pre, str):
                    clean_prereqs.append(pre)
                elif isinstance(pre, dict):
                    clean_prereqs.append(pre.get("code") or pre.get("course_code") or str(pre))

            formatted_c = {
                "code": c.get("code"),
                "title": title,
                "name": name,
                "credit_hours": cr,
                "credits_display": cr_display,
                "is_lab": is_lab,
                "prerequisites": clean_prereqs,
                "year": placement.get("year"),
                "semester": sem_num,
                "program_id": program_id,
            }
            formatted_courses.append(formatted_c)

            if sem_num in semester_labels:
                semesters_dict[semester_labels[sem_num]].append(formatted_c)
            elif sem_num:
                custom_label = f"Semester {sem_num}"
                semesters_dict.setdefault(custom_label, []).append(formatted_c)
            else:
                semesters_dict.setdefault("Electives & Core Requirements", []).append(formatted_c)

        # Retain only semesters that have courses
        clean_semesters = {k: v for k, v in semesters_dict.items() if len(v) > 0}

        return {
            "found": True,
            "program": prg,
            "total_courses": len(formatted_courses),
            "total_semesters": len(clean_semesters),
            "semesters": clean_semesters,
            "curriculum": formatted_courses,
        }

    # ---------------------------------------------------------------------
    # Search & Graph
    # ---------------------------------------------------------------------
    def search(self, query: str, limit: int = 20) -> List[Dict[str, Any]]:
        """Unified multi-entity search."""
        return self.repo.search_academic(query=query, limit=limit)

    def get_graph_stats(self) -> Dict[str, Any]:
        """Knowledge graph statistics."""
        return self.graph.get_graph_stats()

    def get_entity_subgraph(self, entity_type: str, entity_id: str, depth: int = 1) -> Dict[str, Any]:
        """Subgraph for entity visualization."""
        return self.graph.get_entity_subgraph(entity_type=entity_type, entity_id=entity_id, depth=depth)

    # ---------------------------------------------------------------------
    # CourseHub Resource Discovery (Milestone 4)
    # ---------------------------------------------------------------------
    def search_coursehub_resources(
        self,
        query: Optional[str] = None,
        faculty: Optional[str] = None,
        program_id: Optional[str] = None,
        skip: int = 0,
        limit: int = 30,
    ) -> Dict[str, Any]:
        """Search CourseHub course resource links with filtering and pagination."""
        all_matches = self.repo.search_coursehub_resources(
            query=query,
            faculty=faculty,
            program_id=program_id,
            limit=2000,
        )
        faculties = sorted({r.get("faculty") for r in self.repo.get_all_coursehub_resources() if r.get("faculty")})
        return {
            "total": len(all_matches),
            "skip": skip,
            "limit": limit,
            "faculties": faculties,
            "items": all_matches[skip : skip + limit],
        }

    def get_course_resources(self, course_code: str) -> List[Dict[str, Any]]:
        """Return direct CourseHub resource links associated with a catalog course."""
        return self.repo.get_coursehub_resources_for_course(course_code)
