"""
AI Academic Assistant Service for GIKI Nexus (Milestone 3).

Architecture:
  Student asks a question
          |
          v
       Orchestrator (determines question_type: academic | research | hybrid)
          |
          +-------------------+
          |                   |
          v                   v
   Academic Agent       Research Agent
   (Courses, Prereqs,   (Faculty, Research Areas,
    Programs, Units,     Publications, Unit Grouping)
    CourseHub Links)
          |                   |
          +---------+---------+
                    |
                    v
       Organized Grounded Response
       (+ Popular Online & YouTube Courses)
                    |
                    v
                 Student
"""

import json
import logging
import re
from collections import defaultdict
from typing import Any, Dict, List, Optional
from urllib.parse import quote

from backend.app.database.academic_repository import AcademicRepository
from backend.app.graph.service import AcademicGraphService
from backend.app.services.llm_client import UnifiedLLMClient
from backend.app.services.online_resources import recommend_online_resources

logger = logging.getLogger(__name__)

TOPIC_ACRONYMS: Dict[str, str] = {
    "nlp": "natural language processing",
    "ml": "machine learning",
    "dl": "deep learning",
    "cv": "computer vision",
    "ai": "artificial intelligence",
    "os": "operating systems",
    "dsa": "data structures",
    "dbms": "database management",
    "db": "database",
    "sql": "database",
    "cn": "computer networks",
    "oop": "object oriented programming",
    "se": "software engineering",
    "toc": "theory of computation",
    "coa": "computer organization",
    "ca": "computer architecture",
    "llm": "large language models",
    "iot": "internet of things",
    "cfd": "computational fluid dynamics",
    "fem": "finite element",
    "fea": "finite element",
    "cad": "computer aided design",
    "vlsi": "vlsi",
    "dsp": "digital signal processing",
    "dld": "digital logic",
    "hci": "human computer interaction",
}

ACADEMIC_KEYWORDS = {
    "course", "courses", "subject", "syllabus", "credit", "credits", "prereq",
    "prerequisite", "prerequisites", "curriculum", "semester", "roadmap",
    "program", "degree", "bs", "lab", "coursehub", "past paper", "past papers",
    "notes", "slides", "take", "study", "unit", "department", "faculty of",
}

RESEARCH_KEYWORDS = {
    "research", "publication", "publications", "paper", "papers", "journal",
    "conference", "patent", "doi", "professor", "prof", "faculty", "dr",
    "advisor", "supervisor", "fyp", "thesis", "expert", "specialize",
    "specialization", "interests", "citation", "citations", "author",
}

STOPWORDS = {
    "what", "which", "who", "where", "when", "how", "why", "is", "are", "was",
    "were", "do", "does", "did", "can", "could", "should", "would", "the", "a",
    "an", "in", "on", "at", "for", "to", "of", "and", "or", "with", "about",
    "me", "my", "i", "we", "you", "find", "tell", "show", "give", "get", "list",
    "resources", "resource", "coursehub", "link", "links", "access", "please",
    "giki", "offered", "offer", "teach", "teaches", "teaching", "course", "courses",
    "faculty", "professor", "professors", "research", "area", "areas", "papers",
    "publications", "prerequisite", "prerequisites", "prereq", "prereqs", "need",
    "want", "looking", "study", "learn", "suggest", "recommend", "recommended",
    "explain", "info", "information", "details", "detail", "something", "smth",
    "online", "youtube", "popular", "best", "good", "top", "some", "related",
    "field", "fields", "topic", "topics", "subject", "subjects", "semester",
    "also", "any", "available", "there", "this", "that",
    # Generic verbs/nouns around research questions; they match unrelated profiles
    "researches", "researching", "researcher", "researchers", "work", "works",
    "working", "expert", "experts", "specializes", "specialize", "specialise",
    "interested", "anyone", "someone", "people", "members", "member",
}


class Orchestrator:
    """Determines question type (academic, research, or hybrid) and extracts query targets."""

    COURSE_CODE_RE = re.compile(r"\b([A-Za-z]{2,5}\s?\d{3}[A-Za-z]?)\b")

    def __init__(self, llm_client: Optional[UnifiedLLMClient] = None):
        self.llm = llm_client

    def route(self, question: str, use_llm: bool = False) -> Dict[str, Any]:
        q_lower = (question or "").strip().lower()
        tokens = set(re.findall(r"[a-z0-9]+", q_lower))
        course_codes = [c.replace(" ", "").upper() for c in self.COURSE_CODE_RE.findall(question or "")]

        acad_hits = sum(1 for kw in ACADEMIC_KEYWORDS if kw in q_lower) + (2 * len(course_codes))
        res_hits = sum(1 for kw in RESEARCH_KEYWORDS if kw in q_lower)
        # "Who works on X?" asks about people, i.e. faculty
        if re.match(r"^\s*who\b", q_lower) and "teach" not in q_lower and not course_codes:
            res_hits += 2

        # Dual intent triggers (e.g., "who teaches NLP" or "NLP courses and faculty researching NLP")
        if ("teach" in q_lower or "instructor" in q_lower) and (course_codes or acad_hits > 0):
            question_type = "hybrid"
            reason = "Question asks about course instruction/faculty linkage, involving both Academic and Research agents."
        elif acad_hits > 0 and res_hits > 0:
            question_type = "hybrid"
            reason = "Question spans both curriculum/courses and faculty/research entities."
        elif res_hits > acad_hits:
            question_type = "research"
            reason = "Question focuses on faculty profiles, research domains, or scholarly publications."
        elif acad_hits > 0 or course_codes:
            question_type = "academic"
            reason = "Question focuses on courses, prerequisites, degree programs, or CourseHub resources."
        else:
            question_type = "hybrid"
            reason = "General academic inquiry; querying both Academic and Research agents for complete coverage."

        # Optional LLM routing check when ambiguous and requested
        if use_llm and self.llm and acad_hits == 0 and res_hits == 0 and not course_codes:
            llm_res = self.llm.generate(
                system_prompt=(
                    "Classify the university student question into exactly one word: "
                    "'academic' (courses, prerequisites, programs, CourseHub study materials), "
                    "'research' (professors, research areas, publications, FYP supervision), or "
                    "'hybrid' (both). Reply with only one lowercase word."
                ),
                user_prompt=question,
                role="orchestrator",
                temperature=0.0,
                max_tokens=10,
            )
            if llm_res:
                label = llm_res.text.strip().lower().split()[0].strip(".,")
                if label in {"academic", "research", "hybrid"}:
                    question_type = label

        # Extract meaningful search keywords (and expand acronyms like NLP)
        meaningful_words = [
            w for w in re.findall(r"[a-z0-9]{2,}", q_lower)
            if w not in STOPWORDS
        ]
        expanded_terms: List[str] = []
        for w in meaningful_words:
            expanded_terms.append(w)
            if w in TOPIC_ACRONYMS:
                expanded_terms.append(TOPIC_ACRONYMS[w])

        wants_teaching_info = any(
            kw in q_lower for kw in ("teach", "teaches", "instructor", "who takes")
        )
        wants_prereqs = any(
            kw in q_lower for kw in ("prereq", "prerequisite", "prerequisites")
        )

        return {
            "question_type": question_type,
            "reason": reason,
            "course_codes": list(dict.fromkeys(course_codes)),
            "search_terms": list(dict.fromkeys(expanded_terms)),
            "tokens": tokens,
            "wants_teaching_info": wants_teaching_info,
            "wants_prereqs": wants_prereqs,
        }


class AcademicAgent:
    """Retrieves verified course, prerequisite, program, unit, and CourseHub resource data."""

    def __init__(self, repo: AcademicRepository, graph: AcademicGraphService):
        self.repo = repo
        self.graph = graph

    def query(self, question: str, routing: Dict[str, Any]) -> Dict[str, Any]:
        q_lower = question.lower()
        course_codes: List[str] = routing.get("course_codes", [])
        search_terms: List[str] = routing.get("search_terms", [])

        matched_courses: Dict[str, Dict[str, Any]] = {}
        prereq_reports: List[Dict[str, Any]] = []
        coursehub_matches: Dict[str, Dict[str, Any]] = {}
        matched_programs: Dict[str, Dict[str, Any]] = {}
        matched_units: Dict[str, Dict[str, Any]] = {}

        verified_facts: List[str] = []
        missing_or_uncertain: List[str] = []

        # 1. Exact course code lookups
        requested_facts: List[str] = []
        for code in course_codes:
            c = self.repo.get_course(code)
            if c:
                matched_courses[c["code"]] = c
                requested_facts.append(self._prerequisite_fact(c))
                note = self._shared_code_note(code, c)
                if note:
                    missing_or_uncertain.append(note)
            else:
                missing_or_uncertain.append(
                    f"Course code '{code}' was not found in the active {len(self.repo.courses)}-course GIKI Nexus catalog."
                )

        # 2. Keyword & acronym search across courses and CourseHub (combined topic phrase first!)
        # Course codes the user typed were resolved exactly above; searching their text
        # again would drag in look-alikes such as "CE221/CS221" or "CS221L".
        code_tokens = {c.lower() for c in course_codes}
        topic_terms = [t for t in search_terms if t not in code_tokens]
        primary_phrases: List[str] = []
        fallback_phrases: List[str] = []
        if topic_terms:
            non_expanded = [t for t in topic_terms if t not in TOPIC_ACRONYMS.values()]
            if len(non_expanded) > 1:
                primary_phrases.append(" ".join(non_expanded))
            for term in topic_terms:
                if term in TOPIC_ACRONYMS.values():
                    primary_phrases.append(term)
                elif len(term) >= 3:
                    if len(non_expanded) <= 1:
                        primary_phrases.append(term)
                    else:
                        fallback_phrases.append(term)
        if not primary_phrases and not fallback_phrases and not matched_courses and question.strip():
            primary_phrases = [question.strip()]
        primary_phrases = list(dict.fromkeys(primary_phrases))
        fallback_phrases = [p for p in dict.fromkeys(fallback_phrases) if p not in primary_phrases]

        course_scores: Dict[str, int] = {code: 200 for code in matched_courses}

        def _collect_hits(phrases: List[str]) -> None:
            for phrase in phrases[:5]:
                for hit in self.repo.search_academic(phrase, limit=12):
                    etype = hit.get("entity_type")
                    data = hit.get("data", {})
                    score = int(hit.get("score") or 0)
                    if etype == "course" and data.get("code"):
                        c_code = data["code"]
                        matched_courses.setdefault(c_code, data)
                        course_scores[c_code] = max(course_scores.get(c_code, 0), score)
                    elif etype == "unit" and data.get("id"):
                        matched_units.setdefault(data["id"], data)

                for ch in self.repo.search_coursehub_resources(phrase, limit=10):
                    ch_name = (ch.get("name") or "").lower()
                    ch_codes = " ".join(
                        filter(None, [ch.get("code"), ch.get("alt_code"), ch.get("nexus_course_code")])
                    ).lower()
                    linked = (
                        self.repo.get_course(ch["nexus_course_code"])
                        if ch.get("nexus_course_code")
                        else None
                    )
                    linked_desc = (linked.get("description") or "").lower() if linked else ""
                    phrase_low = phrase.lower()
                    phrase_tokens = [t for t in re.findall(r"[a-z0-9]{2,}", phrase_low)]
                    strong_ch = (
                        phrase_low in ch_name
                        or phrase_low in ch_codes
                        or phrase_low in linked_desc
                        or (len(phrase_tokens) > 1 and all(tok in ch_name for tok in phrase_tokens))
                    )
                    if not strong_ch:
                        continue
                    coursehub_matches.setdefault(ch["id"], ch)
                    if linked and linked["code"] not in matched_courses:
                        matched_courses[linked["code"]] = linked
                        ch_score = 75 if phrase_low in ch_name or phrase_low in ch_codes else 45
                        course_scores[linked["code"]] = max(course_scores.get(linked["code"], 0), ch_score)

        # Run high-specificity phrases first; only fall back to individual words
        # if fewer than 2 course/CourseHub hits were found (prevents "machine" -> Turbomachinery).
        _collect_hits(primary_phrases)
        if len(matched_courses) < 2 and len(coursehub_matches) < 2 and fallback_phrases:
            _collect_hits(fallback_phrases)

        # Rank matched courses by relevance and trim tangential description-only hits
        # when strong title/code matches exist.
        ranked_courses = sorted(
            matched_courses.values(),
            key=lambda c: (-course_scores.get(c["code"], 0), c["code"]),
        )
        strong_courses = [c for c in ranked_courses if course_scores.get(c["code"], 0) >= 55]
        if len(strong_courses) >= 3:
            courses_list = strong_courses[:8]
        else:
            courses_list = ranked_courses[:8]

        # 3. Also check program mentions
        for prog in self.repo.get_all_programs():
            pname = (prog.get("name") or "").lower()
            pid = (prog.get("id") or "").lower()
            if pname in q_lower or pid in q_lower or any(tok in pname for tok in search_terms if len(tok) >= 4):
                matched_programs[prog["id"]] = prog

        # 4. Inspect matched courses: prerequisites, unit provenance, CourseHub links/instructors, and gaps
        course_instructors_map: Dict[str, Dict[str, Any]] = {}
        wants_teaching = any(kw in q_lower for kw in ("teach", "teaches", "instructor", "who takes"))
        for c in courses_list:
            code = c["code"]
            title = c.get("name") or c.get("title") or "Untitled Course"
            credits = c.get("credits") or (f"{c['credit_hours']} Cr" if c.get("credit_hours") else None)
            unit_id = c.get("unit")
            unit_src = c.get("unit_mapping_source")

            prereq_info = self.graph.get_course_prerequisites(code)
            prereq_reports.append(prereq_info)

            ch_links = self.repo.get_coursehub_resources_for_course(code)
            for ch in ch_links:
                coursehub_matches.setdefault(ch["id"], ch)

            inst_info = self.repo.get_course_instructors(code)
            if inst_info.get("all_instructors"):
                course_instructors_map[code] = inst_info
                if wants_teaching:
                    names = list(
                        dict.fromkeys(
                            f"{i.get('faculty_name') or i['name']}"
                            + (f" ({i['program_name']})" if i.get("program_name") else "")
                            for i in inst_info["all_instructors"][:8]
                        )
                    )
                    requested_facts.append(
                        f"CourseHub instructors for {code} ({title}): {', '.join(names)}."
                    )
            elif wants_teaching:
                missing_or_uncertain.append(
                    f"No instructors are currently listed for {code} ({title}) on CourseHub or in public GIKI records (NOT present in public GIKI data)."
                )

            desc_note = "syllabus available" if c.get("description") else "no syllabus description in catalog"
            verified_facts.append(
                f"{code} ({title}) — Unit: {(unit_id or 'Unknown').upper()}, "
                f"Credits: {credits or 'Not listed'}, Catalog status: {desc_note}."
            )

            if unit_src == "prefix_based_mapping":
                missing_or_uncertain.append(
                    f"{code}'s department ({(unit_id or '').upper()}) was assigned by course-code prefix mapping "
                    "rather than explicit prospectus table assignment (pending final departmental confirmation)."
                )
            if not c.get("description"):
                missing_or_uncertain.append(f"{code} ({title}) has no detailed syllabus description in the catalog snapshot.")
            if not credits:
                missing_or_uncertain.append(f"{code} ({title}) has no credit-hour breakdown in the catalog snapshot.")
            for unres in prereq_info.get("unresolved_prerequisites", []):
                missing_or_uncertain.append(
                    f"{code} lists prerequisite '{unres}', which does not exist as a standalone course in the active catalog."
                )

        # 5. Note CourseHub-only courses & fallback teaching-assignment limitation
        for ch in list(coursehub_matches.values())[:8]:
            if ch.get("match_status") == "coursehub_only":
                missing_or_uncertain.append(
                    f"CourseHub lists {ch['code']} ({ch['name']}, {ch.get('program_name') or ch.get('faculty')}), "
                    "which is present on CourseHub but not in the 2025 GIKI Prospectus snapshot."
                )

        if wants_teaching and not courses_list:
            missing_or_uncertain.append(
                "Course-to-instructor teaching assignments are NOT present in public GIKI data for that query."
            )

        return {
            "agent": "Academic Agent",
            "courses": courses_list,
            "prerequisites": prereq_reports,
            "programs": list(matched_programs.values())[:5],
            "units": list(matched_units.values())[:5],
            "coursehub_resources": list(coursehub_matches.values())[:8],
            "course_instructors": course_instructors_map,
            # Direct answers for the codes the student asked about come first
            "verified_facts": list(dict.fromkeys(requested_facts + verified_facts)),
            "missing_or_uncertain": list(dict.fromkeys(missing_or_uncertain)),
        }

    def _prerequisite_fact(self, course: Dict[str, Any]) -> str:
        """One plain sentence stating a course's prerequisites (or that none are listed)."""
        code = course["code"]
        title = course.get("name") or course.get("title") or "Untitled Course"
        info = self.graph.get_course_prerequisites(code)
        direct = [p for p in info.get("direct_prerequisites", []) if p.get("status") != "unresolved"]
        unresolved = info.get("unresolved_prerequisites", [])
        if not direct and not unresolved:
            return f"Prerequisites for {code} ({title}): none are listed in the catalog."
        parts = [f"{p['code']} ({p.get('name') or 'unnamed'})" for p in direct]
        parts += [f"{u} (not in the active catalog)" for u in unresolved]
        fact = f"Prerequisites for {code} ({title}): {', '.join(parts)}."
        chain = info.get("prerequisite_chain", [])
        if len(chain) > len(direct):
            fact += f" Full chain: {' → '.join(chain)}."
        return fact

    def _shared_code_note(self, code: str, course: Dict[str, Any]) -> Optional[str]:
        """
        Flag other catalog or CourseHub entries that also use this code
        (e.g. 'CE221/CS221' Digital Logic Design vs. CS221 Data Structures).
        """
        code_u = code.upper()

        def norm(n: str) -> str:
            n = (n or "").lower().replace("&", " and ")
            return " ".join(re.sub(r"[^a-z0-9 ]+", " ", n).split())

        own_name = norm(course.get("name") or "")
        others: List[str] = []
        for c in self.repo.courses:
            other_code = (c.get("code") or "").upper()
            if other_code == course["code"].upper():
                continue
            aliases = re.split(r"[/,\s]+", other_code)
            if code_u in aliases:
                others.append(f"{c['code']} ({c.get('name') or 'unnamed'})")
        for ch in self.repo.search_coursehub_resources(code, limit=20):
            ch_codes = {(ch.get("code") or "").upper(), (ch.get("alt_code") or "").upper()}
            ch_name = (ch.get("name") or "").strip()
            if code_u in ch_codes and norm(ch_name) != own_name:
                others.append(f"{ch.get('code')} ({ch_name}) on CourseHub")
        others = list(dict.fromkeys(others))
        if not others:
            return None
        return (
            f"The code {code_u} is also used for: {'; '.join(others[:4])}. "
            f"This answer refers to {course['code']} ({course.get('name') or 'unnamed'}) — "
            "check which course you mean."
        )


class ResearchAgent:
    """Retrieves verified faculty profiles, research areas, publications, and verification flags."""

    def __init__(self, repo: AcademicRepository, graph: AcademicGraphService):
        self.repo = repo
        self.graph = graph

    def query(self, question: str, routing: Dict[str, Any]) -> Dict[str, Any]:
        search_terms: List[str] = routing.get("search_terms", [])

        matched_faculty: Dict[str, Dict[str, Any]] = {}
        matched_areas: Dict[str, Dict[str, Any]] = {}
        matched_pubs: List[Dict[str, Any]] = []

        verified_facts: List[str] = []
        missing_or_uncertain: List[str] = []

        single_terms = [t for t in search_terms if len(t) >= 3 or t in TOPIC_ACRONYMS]
        non_expanded = [t for t in single_terms if t not in TOPIC_ACRONYMS.values()]
        # Multi-word topic ("machine learning") is the most specific signal
        topic_phrase = " ".join(non_expanded) if len(non_expanded) > 1 else None
        strong_phrases = list(
            dict.fromkeys(
                ([topic_phrase] if topic_phrase else [])
                + [t for t in single_terms if t in TOPIC_ACRONYMS.values()]
            )
        )
        fallback_terms = [t for t in single_terms if t not in strong_phrases]
        if not strong_phrases:
            strong_phrases = fallback_terms
            fallback_terms = []
        if not strong_phrases and question.strip():
            strong_phrases = [question.strip()]

        def _collect_research_hits(phrases: List[str]) -> None:
            for phrase in phrases[:6]:
                for hit in self.repo.search_academic(phrase, limit=15):
                    etype = hit.get("entity_type")
                    data = hit.get("data", {})
                    if etype == "faculty" and data.get("id"):
                        matched_faculty.setdefault(data["id"], data)
                    elif etype == "research_area" and data.get("id"):
                        matched_areas.setdefault(data["id"], data)
                        for fid in data.get("faculty_ids", []):
                            fac = self.repo.get_faculty(fid)
                            if fac:
                                matched_faculty.setdefault(fac["id"], fac)

                # Publication citation keyword search
                p_hits = [
                    p for p in self.repo.publications
                    if phrase in (p.get("citation") or "").lower()
                ][:5]
                for p in p_hits:
                    if p not in matched_pubs:
                        matched_pubs.append(p)
                        fac = self.repo.get_faculty(p.get("faculty_id", ""))
                        if fac:
                            matched_faculty.setdefault(fac["id"], fac)

        _collect_research_hits(strong_phrases)
        if len(matched_faculty) < 2 and not matched_areas and fallback_terms:
            _collect_research_hits(fallback_terms)

        # Also check CourseHub suggested/ambiguous instructor matches if a name is queried
        q_lower = question.lower()
        for link in self.repo.get_all_coursehub_links():
            cname = (link.get("coursehub_name") or "").lower()
            if cname and any(tok in cname for tok in search_terms if len(tok) >= 4):
                if link.get("match_status") in ("suggested", "needs_review"):
                    missing_or_uncertain.append(
                        f"CourseHub instructor name '{link['coursehub_name']}' has status '{link['match_status']}' "
                        f"(candidate: {link.get('suggested_faculty_id') or 'ambiguous single name'}) — not confirmed."
                    )

        # Rank by how well each profile matches the topic, not by discovery order
        scored = [
            (self._relevance(f, strong_phrases, single_terms, matched_areas, matched_pubs), f)
            for f in matched_faculty.values()
        ]
        if any(s > 0 for s, _ in scored):
            scored = [(s, f) for s, f in scored if s > 0]
        if len([s for s, _ in scored if s >= 6]) >= 2:
            scored = [(s, f) for s, f in scored if s >= 6]
        scored.sort(
            key=lambda sf: (sf[0], bool(sf[1].get("verified")), len(self.repo.get_faculty_publications(sf[1]["id"]))),
            reverse=True,
        )
        total_matching_faculty = len(scored)
        faculty_list = [f for _, f in scored][:15]
        for f in faculty_list:
            fid = f["id"]
            desig = f.get("preferred_designation") or f.get("designation") or "Faculty Member"
            units_str = ", ".join(u.upper() for u in f.get("units", [])) or "Unassigned unit"
            pubs = self.repo.get_faculty_publications(fid)
            for p in pubs[:2]:
                if p not in matched_pubs:
                    matched_pubs.append(p)

            if f.get("verified"):
                verified_facts.append(
                    f"{f['name']} ({desig}, {units_str}) — Verified profile; "
                    f"{len(pubs)} indexed publication(s); Interests: {', '.join(f.get('research_interests', [])[:4]) or 'See summary'}."
                )
            else:
                missing_or_uncertain.append(
                    f"{f['name']} ({units_str}) is marked verified=false in the dataset "
                    f"(missing fields: {', '.join(f.get('missing_fields', [])) or 'qualifications/research interests'})."
                )

            if f.get("research_summary") and not f.get("research_interests"):
                missing_or_uncertain.append(
                    f"{f['name']} lists research interests only as a narrative paragraph (not structured topic tags)."
                )

        for ra in list(matched_areas.values())[:5]:
            verified_facts.append(
                f"Research Area '{ra.get('label')}' connects {ra.get('faculty_count', 0)} faculty member(s) "
                f"across {', '.join(u.upper() for u in ra.get('units', [])) or 'GIKI'}."
            )

        if "teach" in q_lower and not matched_pubs and not faculty_list:
            missing_or_uncertain.append(
                "No faculty profile or publication matched that specific teaching query."
            )

        return {
            "agent": "Research Agent",
            "faculty_ranked_by": "topic relevance",
            "total_matching_faculty": total_matching_faculty,
            "faculty": faculty_list,
            "research_areas": list(matched_areas.values())[:6],
            "publications": matched_pubs[:8],
            "verified_facts": list(dict.fromkeys(verified_facts)),
            "missing_or_uncertain": list(dict.fromkeys(missing_or_uncertain)),
        }


    @staticmethod
    def _relevance(
        faculty: Dict[str, Any],
        strong_phrases: List[str],
        single_terms: List[str],
        matched_areas: Dict[str, Dict[str, Any]],
        matched_pubs: List[Dict[str, Any]],
    ) -> int:
        """
        Score how well a faculty profile matches the question's topic.
        Structured research interests count most, then linked research areas,
        then the narrative summary, then publication citations.
        """
        interests = " | ".join(faculty.get("research_interests") or []).lower()
        summary = (faculty.get("research_summary") or "").lower()
        fid = faculty.get("id")
        score = 0
        for phrase in strong_phrases:
            if phrase in interests:
                score += 10
            elif phrase in summary:
                score += 6
        for term in single_terms:
            if term in strong_phrases:
                continue
            if re.search(rf"\b{re.escape(term)}s?\b", interests):
                score += 3
            elif re.search(rf"\b{re.escape(term)}s?\b", summary):
                score += 1
        for area in matched_areas.values():
            if fid in (area.get("faculty_ids") or []):
                label = (area.get("label") or "").lower()
                score += 8 if any(p in label for p in strong_phrases) else 3
        score += min(3, sum(1 for p in matched_pubs if p.get("faculty_id") == fid))
        return score


class AcademicAssistantService:
    """Coordinates Orchestrator, AcademicAgent, ResearchAgent, and Grounded Synthesis."""

    def __init__(
        self,
        repo: AcademicRepository,
        graph: AcademicGraphService,
        llm_client: Optional[UnifiedLLMClient] = None,
    ):
        self.repo = repo
        self.graph = graph
        self.llm = llm_client or UnifiedLLMClient()
        self.orchestrator = Orchestrator(llm_client=self.llm)
        self.academic_agent = AcademicAgent(repo=repo, graph=graph)
        self.research_agent = ResearchAgent(repo=repo, graph=graph)

    def get_status(self) -> Dict[str, Any]:
        return {
            "ready": self.repo.is_loaded and self.graph._is_built,
            "agents": ["Orchestrator", "Academic Agent", "Research Agent", "Grounded Synthesizer"],
            "llm": self.llm.status(),
        }

    def ask(self, question: str, history: Optional[List[Dict[str, str]]] = None) -> Dict[str, Any]:
        clean_q = (question or "").strip()
        if not clean_q:
            raise ValueError("Question cannot be empty.")

        routing = self.orchestrator.route(clean_q, use_llm=True)
        qtype = routing["question_type"]

        agents_used: List[str] = []
        acad_data: Dict[str, Any] = {}
        res_data: Dict[str, Any] = {}

        if qtype in ("academic", "hybrid"):
            agents_used.append("Academic Agent")
            acad_data = self.academic_agent.query(clean_q, routing)

        if qtype in ("research", "hybrid"):
            agents_used.append("Research Agent")
            res_data = self.research_agent.query(clean_q, routing)

        verified_facts = list(
            dict.fromkeys(
                (acad_data.get("verified_facts") or []) + (res_data.get("verified_facts") or [])
            )
        )
        missing_or_uncertain = list(
            dict.fromkeys(
                (acad_data.get("missing_or_uncertain") or [])
                + (res_data.get("missing_or_uncertain") or [])
            )
        )

        if not verified_facts and not acad_data.get("coursehub_resources"):
            missing_or_uncertain.append(
                "No direct records matching your query were found in GIKI Nexus's verified catalog or research datasets."
            )

        # Build clickable citations and CourseHub links
        citations: List[Dict[str, Any]] = []
        for c in acad_data.get("courses", [])[:6]:
            citations.append({
                "entity_type": "course",
                "id": c["code"],
                "label": f"{c['code']}: {c.get('name') or c.get('title')}",
                "internal_path": f"/courses/{quote(c['code'], safe='')}",
            })
        for p in acad_data.get("programs", [])[:3]:
            citations.append({
                "entity_type": "program",
                "id": p["id"],
                "label": p["name"],
                "internal_path": f"/programs/{quote(p['id'], safe='')}",
            })
        for f in res_data.get("faculty", [])[:10]:
            citations.append({
                "entity_type": "faculty",
                "id": f["id"],
                "label": f"{f['name']} ({'Verified' if f.get('verified') else 'Unverified'})",
                "internal_path": f"/faculty/{quote(f['id'], safe='')}",
            })
        for ra in res_data.get("research_areas", [])[:3]:
            ra_label = ra.get("label") or ra["id"]
            citations.append({
                "entity_type": "research_area",
                "id": ra["id"],
                "label": ra_label,
                "internal_path": f"/research?search={quote(ra_label, safe='')}",
            })

        # Deduplicate CourseHub links by URL and prefer links belonging to the
        # selected courses_list or matching the query topic in their title.
        selected_course_codes = {c["code"].upper() for c in acad_data.get("courses", [])}
        topic_phrases = [t.lower() for t in routing.get("search_terms", []) if len(t) >= 3]
        multi_word_topics = [
            " ".join(t for t in topic_phrases if t not in TOPIC_ACRONYMS.values())
        ] if len([t for t in topic_phrases if t not in TOPIC_ACRONYMS.values()]) > 1 else []
        expanded_topics = [t for t in topic_phrases if t in TOPIC_ACRONYMS.values()]
        strong_ch_topics = [p for p in (multi_word_topics + expanded_topics) if p]
        seen_urls = set()
        prioritized_ch: List[Dict[str, Any]] = []
        secondary_ch: List[Dict[str, Any]] = []
        for ch in acad_data.get("coursehub_resources", []):
            url = ch.get("coursehub_url")
            if not url or url in seen_urls:
                continue
            seen_urls.add(url)
            nexus_code = (ch.get("nexus_course_code") or "").upper()
            ch_name_low = (ch.get("name") or "").lower()
            is_primary = (
                (nexus_code and nexus_code in selected_course_codes)
                or (
                    any(tp in ch_name_low for tp in strong_ch_topics)
                    if strong_ch_topics
                    else any(re.search(rf"\b{re.escape(tp)}s?\b", ch_name_low) for tp in topic_phrases)
                )
            )
            entry = {
                "id": ch["id"],
                "code": ch["code"],
                "alt_code": ch.get("alt_code"),
                "name": ch["name"],
                "program_name": ch.get("program_name") or ch.get("faculty"),
                "nexus_course_code": ch.get("nexus_course_code"),
                "coursehub_url": url,
            }
            if is_primary:
                prioritized_ch.append(entry)
            else:
                secondary_ch.append(entry)
        coursehub_links = (prioritized_ch if prioritized_ch else secondary_ch)[:6]

        code_set = {c.lower() for c in routing.get("course_codes", [])}
        topic_only_terms = [t for t in routing.get("search_terms", []) if t not in code_set]
        is_narrow_prereq = routing.get("wants_prereqs") and bool(code_set) and not topic_only_terms
        is_narrow_teaching = routing.get("wants_teaching_info") and bool(code_set) and not topic_only_terms

        online_resources: Dict[str, Any] = {"topics": [], "resources": []}
        if not is_narrow_prereq and not is_narrow_teaching:
            online_resources = recommend_online_resources(
                question=clean_q,
                search_terms=routing.get("search_terms", []),
                matched_courses=acad_data.get("courses", []),
                matched_areas=res_data.get("research_areas", []),
            )

        faculty_groups = self._group_faculty_by_unit(
            res_data.get("faculty", []),
            routing.get("search_terms", []),
        )

        grounding_context = self._build_grounding_context(
            clean_q,
            routing,
            acad_data,
            res_data,
            coursehub_links,
            faculty_groups,
            online_resources,
        )

        llm_result = self._synthesize_with_llm(clean_q, grounding_context, history or [])
        if llm_result:
            answer = self._sanitize_llm_answer(llm_result.text)
            llm_info = {
                "provider": llm_result.provider,
                "model": llm_result.model,
                "mode": llm_result.mode,
            }
        else:
            answer = self._deterministic_grounded_response(
                clean_q,
                routing,
                acad_data,
                res_data,
                coursehub_links,
                faculty_groups,
                online_resources,
            )
            llm_info = {
                "provider": "local",
                "model": "deterministic-grounded-synthesizer",
                "mode": "deterministic_fallback",
            }

        trace = ["Orchestrator", *agents_used, "Grounded Response"]

        return {
            "question": clean_q,
            "question_type": qtype,
            "routing_reason": routing["reason"],
            "agents_used": agents_used,
            "trace": trace,
            "answer": answer,
            "verified_facts": verified_facts[:12],
            "missing_or_uncertain": missing_or_uncertain[:10],
            "citations": citations,
            "coursehub_links": coursehub_links,
            "online_resources": online_resources.get("resources", []),
            "llm_info": llm_info,
        }

    @staticmethod
    def _clean_designation(raw: Optional[str], units: List[str]) -> str:
        desig = (raw or "Faculty Member").strip()
        desig = re.sub(r"\bAssisstant\b", "Assistant", desig, flags=re.IGNORECASE)
        for u in units:
            desig = re.sub(rf"\s*,?\s*\b{re.escape(u)}\b\s*$", "", desig, flags=re.IGNORECASE).strip()
        return desig or "Faculty Member"

    @staticmethod
    def _clean_interests(interests: List[str], search_terms: List[str]) -> List[str]:
        noise = {
            "earlier", "abha", "kingdom of saudi arabia", "saudi arabia", "pakistan",
            "islamabad", "lahore", "karachi", "peshawar", "malaysia", "china", "uk", "usa",
        }
        cleaned: List[str] = []
        for item in interests or []:
            text = (item or "").strip()
            low = text.lower()
            if not text or len(text) > 70 or low in noise:
                continue
            if text not in cleaned:
                cleaned.append(text)

        terms_low = [t.lower() for t in search_terms if len(t) >= 3]
        if terms_low:
            cleaned = [
                item
                for _, item in sorted(
                    enumerate(cleaned),
                    key=lambda idx_val: (
                        -sum(1 for t in terms_low if t in idx_val[1].lower()),
                        idx_val[0],
                    ),
                )
            ]
        return cleaned[:5]

    def _group_faculty_by_unit(
        self, faculty_list: List[Dict[str, Any]], search_terms: List[str]
    ) -> List[Dict[str, Any]]:
        grouped: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        unit_order: List[str] = []

        for f in faculty_list:
            units = f.get("units") or ["other"]
            primary_u = units[0].lower()
            if primary_u not in grouped:
                unit_order.append(primary_u)
            pubs = self.repo.get_faculty_publications(f["id"])
            grouped[primary_u].append({
                "id": f["id"],
                "name": f["name"],
                "internal_path": f"/faculty/{f['id']}",
                "designation": self._clean_designation(
                    f.get("preferred_designation") or f.get("designation"), units
                ),
                "units": [u.upper() for u in units],
                "focus_areas": self._clean_interests(f.get("research_interests") or [], search_terms),
                "email": f.get("email"),
                "publications_count": len(pubs),
            })

        result: List[Dict[str, Any]] = []
        for u_id in unit_order:
            u_obj = self.repo.get_unit(u_id)
            unit_short = (u_obj.get("short") if u_obj else u_id).upper()
            unit_name = (u_obj.get("name") if u_obj else "") or ""
            result.append({
                "unit_code": unit_short,
                "unit_name": unit_name,
                "members": grouped[u_id],
            })
        return result

    @staticmethod
    def _shorten_text(text: Optional[str], limit: int = 190) -> Optional[str]:
        if not text:
            return None
        clean = " ".join(text.split())
        if len(clean) <= limit:
            return clean
        return clean[:limit].rsplit(" ", 1)[0].rstrip(",;:") + "…"

    def _build_grounding_context(
        self,
        question: str,
        routing: Dict[str, Any],
        acad_data: Dict[str, Any],
        res_data: Dict[str, Any],
        coursehub_links: List[Dict[str, Any]],
        faculty_groups: List[Dict[str, Any]],
        online_resources: Dict[str, Any],
    ) -> str:
        requested_codes = routing.get("course_codes", [])
        not_found_codes = [
            c for c in requested_codes if not self.repo.get_course(c)
        ]
        prereq_details: List[Dict[str, Any]] = []
        for c_info in acad_data.get("prerequisites", [])[:4]:
            if not c_info.get("found"):
                continue
            resolved = [
                f"{p['code']} ({p.get('name')})" if p.get("name") else p["code"]
                for p in c_info.get("direct_prerequisites", [])
                if p.get("status") != "unresolved"
            ]
            unresolved = c_info.get("unresolved_prerequisites", [])
            prereq_details.append({
                "course_code": c_info.get("course_code"),
                "direct_prerequisites": resolved + unresolved,
                "prerequisite_chain": c_info.get("prerequisite_chain", []),
            })

        course_instructors_map = acad_data.get("course_instructors") or {}
        has_any_instructors = any(
            bool((course_instructors_map.get(c["code"]) or {}).get("all_instructors"))
            for c in acad_data.get("courses", [])[:6]
        )

        compact = {
            "question": question,
            "question_type": routing["question_type"],
            "intent": {
                "wants_teaching_info": routing.get("wants_teaching_info", False),
                "wants_prereqs": routing.get("wants_prereqs", False),
                "requested_course_codes": requested_codes,
                "not_found_course_codes": not_found_codes,
            },
            "teaching_note": (
                (
                    "CourseHub instructor records are included under courses[].coursehub_instructors; "
                    "courses with an empty list currently have no assigned instructor listed on CourseHub."
                    if has_any_instructors
                    else "No semester instructor assignments are currently listed on CourseHub or GIKI Nexus for the matched course(s)."
                )
                if routing.get("wants_teaching_info")
                else None
            ),
            "courses": [
                {
                    "code": c["code"],
                    "name": c.get("name"),
                    "internal_path": f"/courses/{quote(c['code'], safe='')}",
                    "unit": (c.get("unit") or "").upper() or None,
                    "credits": c.get("credits"),
                    "prerequisites": c.get("prerequisites", []) + c.get("unresolved_prerequisites", []),
                    "description": self._shorten_text(c.get("description"), 260),
                    "offered_in": [o.get("program_id") for o in c.get("offered_in", [])[:4]],
                    "coursehub_instructors": [
                        {
                            "name": inst.get("faculty_name") or inst.get("name"),
                            "coursehub_name": inst.get("name"),
                            "faculty_id": inst.get("faculty_id"),
                            "internal_path": f"/faculty/{inst['faculty_id']}" if inst.get("faculty_id") else None,
                            "designation": inst.get("designation"),
                            "program_name": inst.get("program_name"),
                            "source_kind": inst.get("source_kind"),
                        }
                        for inst in (course_instructors_map.get(c["code"]) or {}).get("all_instructors", [])[:8]
                    ],
                }
                for c in acad_data.get("courses", [])[:6]
            ],
            "prerequisite_details": prereq_details,
            "coursehub_links": coursehub_links,
            "total_matching_faculty": res_data.get("total_matching_faculty", 0),
            "faculty_by_unit": faculty_groups,
            "sample_publications": [
                {"faculty_id": p.get("faculty_id"), "year": p.get("year"), "citation": p.get("citation")}
                for p in res_data.get("publications", [])[:4]
            ],
            "online_courses_and_youtube": online_resources.get("resources", []),
        }
        return json.dumps(compact, ensure_ascii=False, indent=2)

    @staticmethod
    def _sanitize_llm_answer(text: str) -> str:
        """Strip any legacy Missing/Uncertain or Verified Information boilerplate if emitted by an LLM."""
        if not text:
            return text
        normalized = text.replace("\r\n", "\n")
        # Remove any "Missing or Uncertain Information" section (and any preceding horizontal rule)
        # up to the next markdown heading or end of string.
        cleaned = re.sub(
            r"(?im)(?:^\s*---+\s*\n+)?^\s*(?:#{1,4}\s*|\*{1,2})?missing\s+or\s+uncertain\s+information\s*:?(?:\*{1,2})?\s*:?\s*\n[\s\S]*?(?=^\s*#{1,4}\s+\S|\Z)",
            "",
            normalized,
        )
        # Remove standalone "Verified Information" header line if emitted
        cleaned = re.sub(
            r"(?im)^\s*(?:#{1,4}\s*|\*{1,2})?verified\s+information\s*:?(?:\*{1,2})?\s*:?\s*\n+",
            "",
            cleaned,
        )
        cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()
        return cleaned or normalized

    def _synthesize_with_llm(
        self,
        question: str,
        grounding_context: str,
        history: List[Dict[str, str]],
    ):
        system_prompt = (
            "You are the GIKI Nexus AI Academic Assistant for Ghulam Ishaq Khan Institute (GIKI). "
            "Your job is to give a clear, well-organized, genuinely helpful answer like a knowledgeable academic advisor.\n\n"
            "STRICT RULES:\n"
            "1. GIKI Grounding: All GIKI-specific facts (GIKI course codes, course titles, credits, prerequisites, "
            "CourseHub links, faculty names, departments, emails, publications) MUST come strictly from GROUNDED_DATA. "
            "Never invent GIKI courses, GIKI instructors, or CourseHub URLs.\n"
            "2. NO Audit Noise or Missing-Info Blocks: NEVER output sections titled 'Missing or Uncertain Information' "
            "or 'Verified Information'. NEVER mention database snapshots, 'verified=false', missing fields, "
            "prefix-based mappings, or 'not all profiles are detailed'. Present the information naturally and cleanly.\n"
            "   - If `intent.wants_teaching_info` is true, present the instructors listed in `courses[].coursehub_instructors` "
            "(under a `### Course Instructors (via CourseHub)` heading, linking `[Name](internal_path)` when matched), and state concisely if any requested course currently has no instructor listed on CourseHub.\n"
            "   - If `intent.not_found_course_codes` is non-empty, note concisely that those code(s) weren't found in the GIKI catalog.\n"
            "3. Clean Organization:\n"
            "   - Start with a concise 1-2 sentence direct answer.\n"
            "   - For GIKI courses: use a `### GIKI Courses` heading. List each course cleanly with a clickable link "
            "`[CODE — Title](internal_path)`, department/unit and credits (omit any missing fields cleanly), "
            "prerequisites (if any), and a crisp 1-line summary of what the course covers.\n"
            "   - For CourseHub: when `coursehub_links` are present, include a `### CourseHub Study Materials` section "
            "with clickable markdown links for past papers, notes, and slides.\n"
            "   - For GIKI Faculty: use a `### GIKI Faculty` heading and **organize members grouped by Department/Unit** "
            "(e.g. `#### FCSE — Faculty of Computer Science and Engineering`). For each faculty member, show a clickable "
            "link `[Name](internal_path)`, designation, focused research areas, email (if available), and publication count "
            "(only mention publications when > 0).\n"
            "   - For Online Learning (`online_courses_and_youtube`): Whenever `online_courses_and_youtube` is non-empty, "
            "include a `### Popular Online Courses & YouTube Resources` section alongside the GIKI results. Present the "
            "curated courses and YouTube playlists/channels cleanly with clickable links from `online_courses_and_youtube` "
            "(you may also mention 1-2 other famous, widely recognized courses/YouTube series for the topic without fabricating specific URLs).\n"
            "4. Formatting: Use clean headings (`###`, `####`), bold labels, and bullet lists. Keep prose crisp and scannable."
        )
        history_snippet = ""
        if history:
            recent = history[-4:]
            history_snippet = "Recent context:\n" + "\n".join(
                f"- {m.get('role', 'user')}: {self._sanitize_llm_answer(m.get('content') or '')[:200]}"
                for m in recent
            ) + "\n\n"

        user_prompt = (
            f"{history_snippet}"
            f"Student Question: {question}\n\n"
            f"GROUNDED_DATA:\n{grounding_context}"
        )
        return self.llm.generate(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            role="synthesis",
            temperature=0.2,
            max_tokens=1500,
        )

    def _deterministic_grounded_response(
        self,
        question: str,
        routing: Dict[str, Any],
        acad_data: Dict[str, Any],
        res_data: Dict[str, Any],
        coursehub_links: List[Dict[str, Any]],
        faculty_groups: List[Dict[str, Any]],
        online_resources: Dict[str, Any],
    ) -> str:
        sections: List[str] = []
        courses = acad_data.get("courses", [])[:6]
        requested_codes = routing.get("course_codes", [])
        not_found_codes = [c for c in requested_codes if not self.repo.get_course(c)]

        # 1. Direct opening summary
        intro_parts: List[str] = []
        course_inst_map = acad_data.get("course_instructors") or {}
        courses_with_insts = [
            c for c in courses if (course_inst_map.get(c["code"]) or {}).get("all_instructors")
        ]
        if routing.get("wants_teaching_info"):
            if courses_with_insts:
                intro_parts.append(
                    "Here are the course instructor records synced from GIKI CourseHub."
                )
            else:
                intro_parts.append(
                    "No semester instructor assignments are currently listed on CourseHub or GIKI Nexus for those courses."
                )
        if not_found_codes:
            intro_parts.append(
                f"Course code(s) {', '.join(not_found_codes)} were not found in the GIKI Nexus catalog."
            )
        has_online = bool(online_resources.get("resources"))
        if not intro_parts:
            if routing.get("wants_prereqs") and requested_codes:
                intro_parts.append(
                    "Here are the prerequisite details for your requested course(s) in the GIKI catalog."
                )
            elif courses and faculty_groups:
                intro_parts.append(
                    "Here are the relevant GIKI courses, faculty members"
                    + (", and popular online resources" if has_online else "")
                    + " for your query."
                )
            elif courses:
                extras: List[str] = []
                if coursehub_links:
                    extras.append("CourseHub study materials")
                if has_online:
                    extras.append("popular online learning resources")
                if extras:
                    intro_parts.append(
                        f"Here are the relevant GIKI courses along with {' and '.join(extras)}."
                    )
                else:
                    intro_parts.append("Here are the relevant GIKI courses for your query.")
            elif faculty_groups:
                total_f = res_data.get("total_matching_faculty") or sum(len(g["members"]) for g in faculty_groups)
                shown_f = sum(len(g["members"]) for g in faculty_groups)
                intro_parts.append(
                    f"Here are GIKI faculty members working in this area (showing {shown_f} of {total_f} matching profiles), organized by department"
                    + (", along with popular online learning resources." if has_online else ".")
                )
            else:
                intro_parts.append(
                    "No directly matching GIKI courses or faculty profiles were found for that query, so here are recommended online learning resources to explore."
                )
        sections.append(" ".join(intro_parts))

        # 2. Direct prerequisite breakdown when explicitly asked
        if routing.get("wants_prereqs") and requested_codes:
            prereq_lines: List[str] = ["### Prerequisites"]
            for c_info in acad_data.get("prerequisites", [])[:4]:
                if not c_info.get("found"):
                    continue
                c_code = c_info["course_code"]
                c_url = f"/courses/{quote(c_code, safe='')}"
                course_obj = self.repo.get_course(c_code) or {}
                c_name = course_obj.get("name") or ""
                resolved = [
                    f"**[{p['code']}](/courses/{quote(p['code'], safe='')})** ({p['name']})" if p.get("name") else f"**{p['code']}**"
                    for p in c_info.get("direct_prerequisites", [])
                    if p.get("status") != "unresolved"
                ]
                unresolved = [f"**{u}**" for u in c_info.get("unresolved_prerequisites", [])]
                all_p = resolved + unresolved
                if all_p:
                    line = f"- **[{c_code} — {c_name}]({c_url})**: requires {', '.join(all_p)}"
                    chain = c_info.get("prerequisite_chain", [])
                    if len(chain) > len(resolved):
                        line += f" *(Full chain: {' → '.join(chain)})*"
                    prereq_lines.append(line)
                else:
                    prereq_lines.append(f"- **[{c_code} — {c_name}]({c_url})**: No prerequisites listed.")
            if len(prereq_lines) > 1:
                sections.append("\n".join(prereq_lines))

        # 2b. Course Instructors (via CourseHub) when asked who teaches
        if routing.get("wants_teaching_info") and courses:
            inst_lines: List[str] = ["### Course Instructors (via CourseHub)"]
            for c in courses[:6]:
                c_code = c["code"]
                c_title = c.get("name") or c.get("title") or c_code
                insts = (course_inst_map.get(c_code) or {}).get("all_instructors", [])
                if insts:
                    formatted_names: List[str] = []
                    seen_names = set()
                    for inst in insts:
                        disp = inst.get("faculty_name") or inst.get("name")
                        if not disp:
                            continue
                        key_low = disp.lower()
                        if key_low in seen_names:
                            continue
                        seen_names.add(key_low)
                        label = (
                            f"**[{disp}](/faculty/{inst['faculty_id']})**"
                            if inst.get("faculty_id")
                            else f"**{disp}**"
                        )
                        extra: List[str] = []
                        if inst.get("designation"):
                            extra.append(inst["designation"])
                        if inst.get("program_name"):
                            extra.append(inst["program_name"])
                        if extra:
                            label += f" ({', '.join(extra[:2])})"
                        formatted_names.append(label)
                    inst_lines.append(
                        f"- **[{c_code} — {c_title}](/courses/{quote(c_code, safe='')})**: {', '.join(formatted_names)}"
                    )
                else:
                    inst_lines.append(
                        f"- **[{c_code} — {c_title}](/courses/{quote(c_code, safe='')})**: No instructors are currently listed on CourseHub."
                    )
            if len(inst_lines) > 1:
                sections.append("\n".join(inst_lines))

        # 3. GIKI Courses
        if courses:
            c_lines: List[str] = ["### GIKI Courses"]
            for c in courses:
                code = c["code"]
                c_url = f"/courses/{quote(code, safe='')}"
                title = c.get("name") or c.get("title") or "Course"
                meta: List[str] = []
                if c.get("unit"):
                    meta.append(c["unit"].upper())
                if c.get("credits"):
                    meta.append(f"{c['credits']} credits")
                all_prereqs = list(dict.fromkeys((c.get("prerequisites") or []) + (c.get("unresolved_prerequisites") or [])))
                if all_prereqs:
                    meta.append(f"Prereqs: {', '.join(all_prereqs)}")
                meta_str = f" *({' · '.join(meta)})*" if meta else ""
                desc = self._shorten_text(c.get("description"), 165)
                if desc:
                    c_lines.append(f"- **[{code} — {title}]({c_url})**{meta_str}\n  {desc}")
                else:
                    c_lines.append(f"- **[{code} — {title}]({c_url})**{meta_str}")
            sections.append("\n".join(c_lines))

        # 4. CourseHub Study Materials
        if coursehub_links:
            ch_lines: List[str] = ["### CourseHub Study Materials (Past Papers, Notes & Slides)"]
            for ch in coursehub_links[:5]:
                alt = f" / {ch['alt_code']}" if ch.get("alt_code") else ""
                prog = f" — {ch['program_name']}" if ch.get("program_name") else ""
                ch_lines.append(
                    f"- [{ch['code']}{alt}: {ch['name']}]({ch['coursehub_url']}){prog}"
                )
            sections.append("\n".join(ch_lines))

        # 5. GIKI Faculty organized by Department/Unit
        if faculty_groups:
            f_lines: List[str] = ["### GIKI Faculty"]
            for group in faculty_groups:
                header = (
                    f"#### {group['unit_code']} — {group['unit_name']}"
                    if group["unit_name"] and group["unit_name"].upper() != group["unit_code"]
                    else f"#### {group['unit_code']}"
                )
                f_lines.append(header)
                for m in group["members"]:
                    details: List[str] = []
                    if m["focus_areas"]:
                        details.append(f"**Focus:** {', '.join(m['focus_areas'])}")
                    if m["publications_count"] > 0:
                        details.append(f"**Publications:** {m['publications_count']}")
                    if m["email"]:
                        details.append(f"**Email:** `{m['email']}`")
                    line = f"- **[{m['name']}]({m['internal_path']})** — {m['designation']}"
                    if details:
                        line += f"\n  {' · '.join(details)}"
                    f_lines.append(line)
            sections.append("\n".join(f_lines))

        # 6. Popular Online Courses & YouTube Resources
        online_items = online_resources.get("resources") or []
        if online_items:
            o_lines: List[str] = ["### Popular Online Courses & YouTube Resources"]
            for item in online_items:
                note = f" — {item['note']}" if item.get("note") else ""
                o_lines.append(
                    f"- **[{item['title']}]({item['url']})** (*{item['provider']}*){note}"
                )
            sections.append("\n".join(o_lines))

        return "\n\n".join(sections)
