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
    Programs, Units,     Publications, Curation
    CourseHub Links)     & Verification Flags)
          |                   |
          +---------+---------+
                    |
                    v
            Grounded Response
                    |
                    v
                 Student

Strictly adheres to GIKI Nexus's Zero-Invention policy:
every response explicitly distinguishes Verified Information from
Missing or Uncertain Information.
"""

import json
import logging
import re
from typing import Any, Dict, List, Optional, Tuple

from backend.app.database.academic_repository import AcademicRepository
from backend.app.graph.service import AcademicGraphService
from backend.app.services.llm_client import UnifiedLLMClient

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
    "publications", "prerequisite", "prerequisites", "need", "want", "looking",
    # Generic verbs/nouns around research questions; they match unrelated profiles
    "researches", "researching", "researcher", "researchers", "work", "works",
    "working", "expert", "experts", "specializes", "specialize", "specialise",
    "interested", "does", "anyone", "someone", "people",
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

        return {
            "question_type": question_type,
            "reason": reason,
            "course_codes": list(dict.fromkeys(course_codes)),
            "search_terms": list(dict.fromkeys(expanded_terms)),
            "tokens": tokens,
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
        query_phrases: List[str] = []
        if topic_terms:
            non_expanded = [t for t in topic_terms if t not in TOPIC_ACRONYMS.values()]
            if len(non_expanded) > 1:
                query_phrases.append(" ".join(non_expanded))
        for term in topic_terms:
            if term in TOPIC_ACRONYMS.values() or len(term) >= 3:
                query_phrases.append(term)
        if not query_phrases and not matched_courses and question.strip():
            query_phrases = [question.strip()]
        query_phrases = list(dict.fromkeys(query_phrases))

        # First search using combined multi-word topic phrase (highest specificity),
        # then fall back to individual/expanded terms if needed
        for phrase in query_phrases[:5]:
            for hit in self.repo.search_academic(phrase, limit=12):
                etype = hit.get("entity_type")
                data = hit.get("data", {})
                if etype == "course" and data.get("code"):
                    matched_courses.setdefault(data["code"], data)
                elif etype == "unit" and data.get("id"):
                    matched_units.setdefault(data["id"], data)

            for ch in self.repo.search_coursehub_resources(phrase, limit=10):
                coursehub_matches.setdefault(ch["id"], ch)
                if ch.get("nexus_course_code") and ch["nexus_course_code"] not in matched_courses:
                    linked = self.repo.get_course(ch["nexus_course_code"])
                    if linked:
                        matched_courses[linked["code"]] = linked

        # 3. Also check program mentions
        for prog in self.repo.get_all_programs():
            pname = (prog.get("name") or "").lower()
            pid = (prog.get("id") or "").lower()
            if pname in q_lower or pid in q_lower or any(tok in pname for tok in search_terms if len(tok) >= 4):
                matched_programs[prog["id"]] = prog

        # 4. Inspect matched courses: prerequisites, unit provenance, CourseHub links, and gaps
        courses_list = list(matched_courses.values())[:8]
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

        # 5. Note CourseHub-only courses & explicit teaching-assignment limitation
        for ch in list(coursehub_matches.values())[:8]:
            if ch.get("match_status") == "coursehub_only":
                missing_or_uncertain.append(
                    f"CourseHub lists {ch['code']} ({ch['name']}, {ch.get('program_name') or ch.get('faculty')}), "
                    "which is present on CourseHub but not in the 2025 GIKI Prospectus snapshot."
                )

        if "teach" in q_lower or "instructor" in q_lower or "who takes" in q_lower:
            missing_or_uncertain.append(
                "Course-to-instructor teaching assignments (which faculty member teaches a specific course this semester) "
                "are NOT present in public GIKI data or GIKI Nexus; they live only in CourseHub's private operational database."
            )

        return {
            "agent": "Academic Agent",
            "courses": courses_list,
            "prerequisites": prereq_reports,
            "programs": list(matched_programs.values())[:5],
            "units": list(matched_units.values())[:5],
            "coursehub_resources": list(coursehub_matches.values())[:8],
            # Direct answers for the codes the student asked about come first
            "verified_facts": list(dict.fromkeys(requested_facts + verified_facts)),
            "missing_or_uncertain": list(dict.fromkeys(missing_or_uncertain)),
        }

    def _prerequisite_fact(self, course: Dict[str, Any]) -> str:
        """One plain sentence stating a course's prerequisites (or that none are listed)."""
        code = course["code"]
        title = course.get("name") or course.get("title") or "Untitled Course"
        info = self.graph.get_course_prerequisites(code)
        direct = info.get("direct_prerequisites", [])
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
        query_phrases = list(dict.fromkeys(([topic_phrase] if topic_phrase else []) + single_terms))
        if not query_phrases and question.strip():
            query_phrases = [question.strip()]

        # Search faculty & research areas across expanded terms
        for phrase in query_phrases[:6]:
            for hit in self.repo.search_academic(phrase, limit=12):
                etype = hit.get("entity_type")
                data = hit.get("data", {})
                if etype == "faculty" and data.get("id"):
                    matched_faculty.setdefault(data["id"], data)
                elif etype == "research_area" and data.get("id"):
                    matched_areas.setdefault(data["id"], data)
                    for fid in data.get("faculty_ids", [])[:6]:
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
        strong_phrases = [p for p in query_phrases if p == topic_phrase or p in TOPIC_ACRONYMS.values()]
        scored = [
            (self._relevance(f, strong_phrases, single_terms, matched_areas, matched_pubs), f)
            for f in matched_faculty.values()
        ]
        if any(s > 0 for s, _ in scored):
            scored = [(s, f) for s, f in scored if s > 0]
        scored.sort(
            key=lambda sf: (sf[0], bool(sf[1].get("verified")), len(self.repo.get_faculty_publications(sf[1]["id"]))),
            reverse=True,
        )
        faculty_list = [f for _, f in scored][:8]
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
            if re.search(rf"\b{re.escape(term)}", interests):
                score += 3
            elif re.search(rf"\b{re.escape(term)}", summary):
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
        for c in acad_data.get("courses", [])[:5]:
            citations.append({
                "entity_type": "course",
                "id": c["code"],
                "label": f"{c['code']}: {c.get('name') or c.get('title')}",
                "internal_path": f"/courses/{c['code']}",
            })
        for p in acad_data.get("programs", [])[:3]:
            citations.append({
                "entity_type": "program",
                "id": p["id"],
                "label": p["name"],
                "internal_path": f"/programs/{p['id']}",
            })
        for f in res_data.get("faculty", [])[:5]:
            citations.append({
                "entity_type": "faculty",
                "id": f["id"],
                "label": f"{f['name']} ({'Verified' if f.get('verified') else 'Unverified'})",
                "internal_path": f"/faculty/{f['id']}",
            })
        for ra in res_data.get("research_areas", [])[:3]:
            citations.append({
                "entity_type": "research_area",
                "id": ra["id"],
                "label": ra.get("label") or ra["id"],
                "internal_path": f"/research?search={ra.get('label') or ra['id']}",
            })

        coursehub_links = [
            {
                "id": ch["id"],
                "code": ch["code"],
                "alt_code": ch.get("alt_code"),
                "name": ch["name"],
                "program_name": ch.get("program_name") or ch.get("faculty"),
                "nexus_course_code": ch.get("nexus_course_code"),
                "coursehub_url": ch["coursehub_url"],
            }
            for ch in acad_data.get("coursehub_resources", [])[:6]
        ]

        grounding_context = self._build_grounding_context(
            clean_q, routing, acad_data, res_data, verified_facts, missing_or_uncertain, coursehub_links
        )

        llm_result = self._synthesize_with_llm(clean_q, grounding_context, history or [])
        if llm_result:
            answer = llm_result.text
            llm_info = {
                "provider": llm_result.provider,
                "model": llm_result.model,
                "mode": llm_result.mode,
            }
        else:
            answer = self._deterministic_grounded_response(
                clean_q, routing, acad_data, res_data, verified_facts, missing_or_uncertain, coursehub_links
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
            "llm_info": llm_info,
        }

    def _build_grounding_context(
        self,
        question: str,
        routing: Dict[str, Any],
        acad_data: Dict[str, Any],
        res_data: Dict[str, Any],
        verified_facts: List[str],
        missing_or_uncertain: List[str],
        coursehub_links: List[Dict[str, Any]],
    ) -> str:
        compact = {
            "question": question,
            "question_type": routing["question_type"],
            "verified_facts": verified_facts[:10],
            "courses": [
                {
                    "code": c["code"],
                    "name": c.get("name"),
                    "credits": c.get("credits"),
                    "unit": c.get("unit"),
                    "unit_mapping_source": c.get("unit_mapping_source"),
                    "prerequisites": c.get("prerequisites", []),
                    "unresolved_prerequisites": c.get("unresolved_prerequisites", []),
                    "description": (c.get("description") or "")[:350] or None,
                    "offered_in": [o.get("program_id") for o in c.get("offered_in", [])[:4]],
                }
                for c in acad_data.get("courses", [])[:5]
            ],
            "coursehub_links": coursehub_links,
            "faculty": [
                {
                    "id": f["id"],
                    "name": f["name"],
                    "designation": f.get("preferred_designation") or f.get("designation"),
                    "units": f.get("units", []),
                    "verified": f.get("verified"),
                    "research_interests": f.get("research_interests", [])[:6],
                    "email": f.get("email"),
                    "missing_fields": f.get("missing_fields", []),
                }
                for f in res_data.get("faculty", [])[:5]
            ],
            "research_areas": [
                {
                    "label": ra.get("label"),
                    "faculty_count": ra.get("faculty_count"),
                    "units": ra.get("units", []),
                }
                for ra in res_data.get("research_areas", [])[:5]
            ],
            "sample_publications": [
                {"faculty_id": p.get("faculty_id"), "year": p.get("year"), "citation": p.get("citation")}
                for p in res_data.get("publications", [])[:4]
            ],
            "missing_or_uncertain": missing_or_uncertain[:10],
        }
        return json.dumps(compact, ensure_ascii=False, indent=2)

    def _synthesize_with_llm(
        self,
        question: str,
        grounding_context: str,
        history: List[Dict[str, str]],
    ):
        system_prompt = (
            "You are the GIKI Nexus AI Academic Assistant for Ghulam Ishaq Khan Institute (GIKI). "
            "You must answer ONLY from the provided GROUNDED_DATA JSON. "
            "Follow these strict rules:\n"
            "1. Never invent courses, prerequisites, faculty names, emails, instructors, or citations.\n"
            "2. Clearly organize your response into two explicit sections:\n"
            "   **Verified Information** — facts directly supported by the retrieved records.\n"
            "   **Missing or Uncertain Information** — explicit gaps, unverified records (verified=false), "
            "prefix-mapped units awaiting confirmation, unresolved prerequisite codes, or data not in the snapshot "
            "(such as which instructor teaches a specific course).\n"
            "3. When `coursehub_links` are present, include the exact markdown link(s) to CourseHub "
            "(e.g., `[CourseHub: AI361 - Natural Language Processing](https://www.gikicoursehub.app/course/2727)`) "
            "so the student can access past papers, lecture notes, and slides.\n"
            "4. Keep the tone concise, helpful, and student-friendly."
        )
        history_snippet = ""
        if history:
            recent = history[-4:]
            history_snippet = "Recent context:\n" + "\n".join(
                f"- {m.get('role', 'user')}: {(m.get('content') or '')[:200]}" for m in recent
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
            max_tokens=1100,
        )

    @staticmethod
    def _deterministic_grounded_response(
        question: str,
        routing: Dict[str, Any],
        acad_data: Dict[str, Any],
        res_data: Dict[str, Any],
        verified_facts: List[str],
        missing_or_uncertain: List[str],
        coursehub_links: List[Dict[str, Any]],
    ) -> str:
        lines: List[str] = ["### Verified Information"]
        if verified_facts:
            for fact in verified_facts[:8]:
                lines.append(f"- {fact}")
        else:
            lines.append("- No directly matching records were found in the GIKI Nexus catalog or research dataset.")

        if coursehub_links:
            lines.append("\n### CourseHub Resource Links")
            for ch in coursehub_links[:5]:
                alt = f" (alt: {ch['alt_code']})" if ch.get("alt_code") else ""
                lines.append(
                    f"- [{ch['code']}{alt} — {ch['name']} ({ch['program_name']})]({ch['coursehub_url']})"
                )

        lines.append("\n### Missing or Uncertain Information")
        if missing_or_uncertain:
            for gap in missing_or_uncertain[:6]:
                lines.append(f"- {gap}")
        else:
            lines.append("- No missing fields or unresolved gaps detected in the retrieved records.")

        return "\n".join(lines)
