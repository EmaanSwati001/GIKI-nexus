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
        """Query about NLP should retrieve NLP courses, CourseHub URLs, and online resources cleanly."""
        resp = self.assistant.ask("I want to study NLP and access CourseHub resources")
        self.assertIn("Academic Agent", resp["agents_used"])
        self.assertGreater(len(resp["verified_facts"]), 0)
        self.assertTrue(
            any("gikicoursehub.app/course/2727" in ch["coursehub_url"] for ch in resp["coursehub_links"])
        )
        self.assertIn("GIKI Courses", resp["answer"])
        self.assertIn("Popular Online Courses & YouTube Resources", resp["answer"])
        self.assertGreater(len(resp["online_resources"]), 0)
        self.assertNotIn("Missing or Uncertain Information", resp["answer"])
        self.assertNotIn("Verified Information", resp["answer"])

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
        """Asking who teaches returns CourseHub instructors where listed and reports gaps honestly."""
        resp_cs = self.assistant.ask("Who teaches CS101 or AI351 this semester?")
        self.assertTrue(
            any("CourseHub instructors for CS101" in item for item in resp_cs["verified_facts"])
        )
        self.assertIn("Qasim Riaz", resp_cs["answer"])

        resp_gap = self.assistant.ask("Who teaches AF451 this semester?")
        self.assertTrue(
            any("NOT present in public GIKI data" in item for item in resp_gap["missing_or_uncertain"])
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

    def test_topic_search_avoids_noise_and_includes_online_courses(self):
        """Searching 'machine learning courses' shouldn't pull unrelated turbomachinery courses."""
        resp = self.assistant.ask("machine learning courses")
        cited_codes = {c["id"] for c in resp["citations"] if c["entity_type"] == "course"}
        self.assertNotIn("ME322", cited_codes)
        self.assertNotIn("ME322", resp["answer"])
        self.assertGreater(len(resp["online_resources"]), 0)
        self.assertIn("Popular Online Courses & YouTube Resources", resp["answer"])
        self.assertNotIn("Missing or Uncertain Information", resp["answer"])

    def test_faculty_organized_by_unit_without_audit_noise(self):
        """Research responses group faculty by department/unit and omit internal audit flags."""
        resp = self.assistant.ask("Which faculty members research Machine Learning?")
        self.assertIn("### GIKI Faculty", resp["answer"])
        self.assertIn("#### FCSE", resp["answer"])
        self.assertIn("Popular Online Courses & YouTube Resources", resp["answer"])
        self.assertNotIn("Missing or Uncertain Information", resp["answer"])
        self.assertNotIn("verified=false", resp["answer"])
        self.assertNotIn("0 indexed publication(s)", resp["answer"])

    def test_ai331_prerequisite_not_duplicated(self):
        """Unresolved prerequisite AI321 should not appear duplicated as 'AI321 (unnamed), AI321'."""
        resp = self.assistant.ask("What are the prerequisites for AI331?")
        self.assertNotIn("AI321 (unnamed)", resp["verified_facts"][0])
        self.assertNotIn("Missing or Uncertain Information", resp["answer"])

    def test_llm_sanitizer_strips_legacy_missing_info_sections(self):
        """Even if an LLM emits legacy Verified/Missing headers, the sanitizer removes them."""
        raw = (
            "### Verified Information\n"
            "Here are GIKI faculty working on ML.\n\n"
            "### GIKI Faculty\n"
            "- **[Dr. Ambreen Nazir](/faculty/dr-ambreen-nazir)**\n\n"
            "**Missing or Uncertain Information**\n"
            "- The full list of all 13 faculty members is not provided in the snapshot.\n\n"
            "### Popular Online Courses & YouTube Resources\n"
            "- Machine Learning Specialization"
        )
        cleaned = self.assistant._sanitize_llm_answer(raw)
        self.assertNotIn("Missing or Uncertain Information", cleaned)
        self.assertNotIn("Verified Information", cleaned)
        self.assertIn("### GIKI Faculty", cleaned)
        self.assertIn("### Popular Online Courses & YouTube Resources", cleaned)

        raw_colon_hr = (
            "### GIKI Faculty\r\n"
            "- **[Dr. Ambreen Nazir](/faculty/dr-ambreen-nazir)**\r\n\r\n"
            "---\r\n\r\n"
            "**Missing or Uncertain Information:**\r\n"
            "- Specific details regarding FEE are not explicitly named."
        )
        cleaned_colon = self.assistant._sanitize_llm_answer(raw_colon_hr)
        self.assertNotIn("Missing or Uncertain Information", cleaned_colon)
        self.assertFalse(cleaned_colon.endswith("---"))
        self.assertIn("### GIKI Faculty", cleaned_colon)

    def test_per_user_chat_history_persistence_and_isolation(self):
        """Signed-in user chats save automatically, isolate across accounts, rename, and delete."""
        from fastapi import HTTPException
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
        from backend.app.core import auth as core_auth
        from backend.app.database.session import Base, init_db

        engine = create_engine("sqlite:///:memory:", echo=False)
        init_db(engine)
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        db = SessionLocal()
        try:
            # Signed out cannot access conversation history
            core_auth.set_current_user(None)
            with self.assertRaises(HTTPException) as ctx_unauth:
                assistant_routes.list_conversations(db=db)
            self.assertEqual(ctx_unauth.exception.status_code, 401)

            # Signed-in User A sends first turn -> creates conversation
            core_auth.set_current_user(
                core_auth.AuthUser(email="alice@gmail.com", name="Alice", expires_at=9_999_999_999)
            )
            r1 = assistant_routes.ask_assistant(
                payload=assistant_routes.AssistantAskRequest(question="Who teaches CS101?"),
                service=self.assistant,
                db=db,
            )
            conv_id = r1["conversation_id"]
            self.assertIsNotNone(conv_id)

            # Follow-up turn appends to same conversation
            r2 = assistant_routes.ask_assistant(
                payload=assistant_routes.AssistantAskRequest(
                    question="What are the prerequisites for CS222?",
                    conversation_id=conv_id,
                ),
                service=self.assistant,
                db=db,
            )
            self.assertEqual(r2["conversation_id"], conv_id)

            convs_a = assistant_routes.list_conversations(db=db)
            self.assertEqual(len(convs_a), 1)
            self.assertEqual(convs_a[0]["message_count"], 4)

            detail = assistant_routes.get_conversation(conv_id, db=db)
            self.assertEqual([m["role"] for m in detail["messages"]], ["user", "assistant", "user", "assistant"])

            renamed = assistant_routes.rename_conversation(
                conv_id,
                payload=assistant_routes.ConversationRenameRequest(title="CS101 & Prereqs"),
                db=db,
            )
            self.assertEqual(renamed["title"], "CS101 & Prereqs")

            # User B cannot see or access User A's chat
            core_auth.set_current_user(
                core_auth.AuthUser(email="bob@gmail.com", name="Bob", expires_at=9_999_999_999)
            )
            self.assertEqual(assistant_routes.list_conversations(db=db), [])
            with self.assertRaises(HTTPException) as ctx_iso:
                assistant_routes.get_conversation(conv_id, db=db)
            self.assertEqual(ctx_iso.exception.status_code, 404)

            # User A deletes their chat cleanly
            core_auth.set_current_user(
                core_auth.AuthUser(email="alice@gmail.com", name="Alice", expires_at=9_999_999_999)
            )
            deleted = assistant_routes.delete_conversation(conv_id, db=db)
            self.assertTrue(deleted["deleted"])
            self.assertEqual(assistant_routes.list_conversations(db=db), [])
        finally:
            core_auth.set_current_user(None)
            db.close()
            Base.metadata.drop_all(bind=engine)


if __name__ == "__main__":
    unittest.main()
