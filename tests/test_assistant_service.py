"""
Automated tests for GIKI Nexus AI Academic Assistant (Milestone 3).
Verifies Orchestrator routing, AcademicAgent, ResearchAgent, Grounded Response
distinction between verified vs missing/uncertain data, and CourseHub resource links.
"""

import unittest

from backend.app.api.routes import assistant as assistant_routes
from backend.app.core.config import settings
from backend.app.data_processing.pipeline import ensure_processed_datasets
from backend.app.database.academic_repository import AcademicRepository
from backend.app.graph.service import AcademicGraphService
from backend.app.services.assistant_service import AcademicAssistantService
from backend.app.services.llm_client import UnifiedLLMClient


class _OfflineLLMClient(UnifiedLLMClient):
    """Stub LLM client for deterministic offline unit testing."""

    def generate(self, system_prompt, user_prompt, role="synthesis", temperature=0.2, max_tokens=1200):
        return None


class TestAcademicAssistant(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ensure_processed_datasets(processed_dir=settings.PROCESSED_DATA_DIR)
        cls.repo = AcademicRepository(settings.PROCESSED_DATA_DIR)
        cls.repo.load_datasets()
        cls.graph = AcademicGraphService()
        cls.graph.build_graph(cls.repo)
        cls.assistant = AcademicAssistantService(
            repo=cls.repo,
            graph=cls.graph,
            llm_client=_OfflineLLMClient(),
        )

    def test_orchestrator_routing(self):
        """Verify Orchestrator distinguishes academic, research, and hybrid queries."""
        r_acad = self.assistant.orchestrator.route("What are the prerequisites for CS221?")
        self.assertEqual(r_acad["question_type"], "academic")

        r_res = self.assistant.orchestrator.route("Which professors publish papers on Computer Vision?")
        self.assertEqual(r_res["question_type"], "research")

        r_hyb = self.assistant.orchestrator.route("Who teaches CS101 and what are their research papers?")
        self.assertEqual(r_hyb["question_type"], "hybrid")

    def test_nlp_query_returns_courses_and_coursehub_links(self):
        """Query about NLP should retrieve NLP courses and direct CourseHub resource URLs."""
        resp = self.assistant.ask("I want to study NLP and access CourseHub resources")
        self.assertIn("Academic Agent", resp["agents_used"])
        self.assertGreater(len(resp["verified_facts"]), 0)
        self.assertTrue(
            any("gikicoursehub.app/course/2727" in ch["coursehub_url"] for ch in resp["coursehub_links"])
        )
        self.assertIn("Verified Information", resp["answer"])
        self.assertIn("Missing or Uncertain Information", resp["answer"])

    def test_general_topic_queries_return_coursehub_links(self):
        """Any topic/acronym query (not only NLP) retrieves relevant CourseHub resource links."""
        cases = [
            ("I want courses and CourseHub resources about SQL", {"CS232"}),
            ("Show me courses about robotics", {"EE452", "ME461", "ME448"}),
            ("Find thermodynamics resources on CourseHub", {"CH214", "ME231", "ME232"}),
        ]
        for question, expected_codes in cases:
            resp = self.assistant.ask(question)
            self.assertIn("Academic Agent", resp["agents_used"])
            returned_codes = {ch["code"] for ch in resp["coursehub_links"]}
            self.assertTrue(
                returned_codes & expected_codes,
                f"Expected one of {expected_codes} for {question!r}, got {returned_codes}",
            )
            self.assertTrue(
                all(ch["coursehub_url"].startswith("https://www.gikicoursehub.app/course/") for ch in resp["coursehub_links"])
            )

    def test_unresolved_prerequisite_flagged_as_uncertain(self):
        """Querying AI331 should explicitly surface unresolved prerequisite AI321."""
        resp = self.assistant.ask("What are the prerequisites for AI331?")
        self.assertTrue(any("AI321" in item for item in resp["missing_or_uncertain"]))

    def test_teaching_assignment_gap_explicitly_reported(self):
        """Asking who teaches a course must never hallucinate an instructor."""
        resp = self.assistant.ask("Who teaches CS101 this semester?")
        self.assertTrue(
            any("NOT present in public GIKI data" in item for item in resp["missing_or_uncertain"])
        )

    def test_research_agent_retrieves_verified_faculty_and_publications(self):
        """Research query returns verified faculty profiles and research areas."""
        resp = self.assistant.ask("Which faculty members research Machine Learning?")
        self.assertIn("Research Agent", resp["agents_used"])
        self.assertGreater(len(resp["verified_facts"]), 0)
        self.assertTrue(any(c["entity_type"] == "faculty" for c in resp["citations"]))

    def test_requested_course_prerequisites_stated_first(self):
        """The first verified fact answers the prerequisite question directly."""
        res = self.assistant.ask("What are the prerequisites for CS222?")
        self.assertTrue(res["verified_facts"][0].startswith("Prerequisites for CS222"))
        self.assertIn("CS112", res["verified_facts"][0])

        res_none = self.assistant.ask("What are the prerequisites for CS221?")
        self.assertIn("none are listed", res_none["verified_facts"][0])

    def test_shared_course_code_is_flagged(self):
        """CS221 is also used by Digital Logic Design; the answer must say so."""
        res = self.assistant.ask("What are the prerequisites for CS221?")
        notes = [m for m in res["missing_or_uncertain"] if "also used for" in m]
        self.assertEqual(len(notes), 1)
        self.assertIn("Digital Logic Design", notes[0])
        # Look-alike codes are no longer pulled in as separate matches
        cited_codes = [c["id"] for c in res["citations"] if c["entity_type"] == "course"]
        self.assertNotIn("CE221/CS221", cited_codes)
        self.assertNotIn("CS221L", cited_codes)

    def test_faculty_ranked_by_topic_relevance(self):
        """Top results for a topic list it among their research interests."""
        for question, topic in (
            ("Who researches machine learning?", "machine learning"),
            ("who works on computational fluid dynamics", "computational fluid dynamics"),
        ):
            res = self.assistant.ask(question)
            self.assertEqual(res["question_type"], "research")
            faculty = res["citations"]
            faculty_ids = [c["id"] for c in faculty if c["entity_type"] == "faculty"][:3]
            self.assertTrue(faculty_ids, question)
            for fid in faculty_ids:
                f = self.repo.get_faculty(fid)
                text = (" ".join(f.get("research_interests") or []) + " " + (f.get("research_summary") or "")).lower()
                self.assertIn(topic, text, f"{fid} ranked top for '{question}'")

    def test_fastapi_assistant_endpoints(self):
        """Verify GET /api/v1/assistant/status and POST /api/v1/assistant/ask route handlers."""
        st = assistant_routes.assistant_status(service=self.assistant)
        self.assertTrue(st["ready"])
        self.assertIn("Orchestrator", st["agents"])

        body = assistant_routes.ask_assistant(
            payload=assistant_routes.AssistantAskRequest(question="Show me NLP CourseHub resources"),
            service=self.assistant,
        )
        self.assertEqual(body["trace"][0], "Orchestrator")
        self.assertEqual(body["trace"][-1], "Grounded Response")
        self.assertTrue(
            any("gikicoursehub.app/course/2727" in ch["coursehub_url"] for ch in body["coursehub_links"])
        )


if __name__ == "__main__":
    unittest.main()
