"""
Tests for project categories (FYP, Research, Hackathon, Course, General)
and official GIKI FCSE FYP Handbook rule enforcement & compliance checks.
"""

import unittest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from fastapi import HTTPException
from backend.app.core import auth as core_auth
from backend.app.database.session import Base, init_db
from backend.app.api.routes import teammates as routes
from backend.app.models.teammates import ProjectType, InterestStatus, ProfileVisibility
from backend.app.schemas.teammates import (
    ProfileCreate,
    ProjectCreate,
    ProjectUpdate,
    InterestCreate,
    InterestRespondRequest,
    FeedPostCreate,
    FeedReplyCreate,
    FeedLikeRequest,
)


class TestFypAndProjectCategories(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:", echo=False)
        init_db(self.engine)
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        self.db = SessionLocal()

    def tearDown(self):
        self.db.close()
        Base.metadata.drop_all(bind=self.engine)

    def _make_profile(self, name: str, year: int = 3, programme: str = "BS Computer Science"):
        return routes.create_profile(
            data=ProfileCreate(
                display_name=name,
                email=f"{name.lower().replace(' ', '.')}@giki.edu.pk",
                programme=programme,
                academic_year=year,
                technical_skills=["Python", "PyTorch"],
                preferred_domains=["Artificial Intelligence"],
                preferred_roles=["ML Engineer"],
            ),
            db=self.db,
        )

    def test_fyp_rules_endpoint_exposes_handbook_policies(self):
        rules = routes.get_fyp_rules()
        self.assertEqual(rules["credit_hours"], 6)
        self.assertEqual(rules["team_size"]["standard_max"], 3)
        self.assertEqual(rules["team_size"]["absolute_max"], 4)
        self.assertEqual(rules["plagiarism_max_similarity_pct"], 19)
        self.assertEqual(len(rules["assessments"]), 6)
        self.assertEqual(sum(a["weight_pct"] for a in rules["assessments"]), 100)
        self.assertEqual(len(rules["sdgs"]), 17)

    def test_fyp_enforces_three_member_limit_unless_coordinator_approved(self):
        owner = self._make_profile("Senior Lead", year=4)
        # 1 owner + 3 open spots = 4 total without fourth_member_approved -> blocked
        with self.assertRaises(HTTPException) as ctx:
            routes.create_project(
                data=ProjectCreate(
                    owner_id=owner.id,
                    title="FYP Without 4th Approval",
                    description="Testing GIKI FYP Handbook group size limits.",
                    project_type=ProjectType.FYP,
                    details={"hosting_unit": "FCSE", "fourth_member_approved": False},
                    additional_members_needed=3,
                ),
                x_ownership_key=owner.ownership_key,
                db=self.db,
            )
        self.assertEqual(ctx.exception.status_code, 400)
        self.assertIn("FYP Coordinator", ctx.exception.detail)

        # 1 owner + 4 open spots = 5 total -> always blocked even with approval
        with self.assertRaises(HTTPException) as ctx5:
            routes.create_project(
                data=ProjectCreate(
                    owner_id=owner.id,
                    title="FYP Five Members",
                    description="Exceeds hard limit of 4 members.",
                    project_type=ProjectType.FYP,
                    details={"hosting_unit": "FCSE", "fourth_member_approved": True},
                    additional_members_needed=4,
                ),
                x_ownership_key=owner.ownership_key,
                db=self.db,
            )
        self.assertEqual(ctx5.exception.status_code, 400)

        # 1 owner + 3 open spots WITH fourth_member_approved=True -> allowed
        fyp4 = routes.create_project(
            data=ProjectCreate(
                owner_id=owner.id,
                title="Approved 4-Member FYP",
                description="FYP with prior FYP Coordinator approval for 4th member.",
                project_type=ProjectType.FYP,
                details={
                    "hosting_unit": "FCSE",
                    "supervisor_name": "Dr. Ambreen Nazir",
                    "fourth_member_approved": True,
                    "cep_attributes": ["No obvious solution; requires abstract thinking and originality in analysis"],
                    "sdg_goals": ["SDG 9: Industry, Innovation, and Infrastructure"],
                },
                additional_members_needed=3,
            ),
            x_ownership_key=owner.ownership_key,
            db=self.db,
        )
        self.assertEqual(fyp4.project_type, ProjectType.FYP)
        self.assertEqual(fyp4.fyp_compliance["overall_status"], "compliant")
        self.assertEqual(fyp4.fyp_compliance["max_team_size"], 4)

    def test_project_type_filtering_and_idfyp_recommendations(self):
        lead = self._make_profile("CS Senior", year=4, programme="BS Computer Science")
        ee_student = self._make_profile("EE Senior", year=4, programme="BS Electrical Engineering")

        fyp = routes.create_project(
            data=ProjectCreate(
                owner_id=lead.id,
                title="IDFYP Smart Campus Grid",
                description="Inter-disciplinary FYP combining FCSE ML forecasting and FEE power hardware.",
                project_type=ProjectType.FYP,
                details={"is_idfyp": True, "hosting_unit": "FCSE", "supervisor_name": "Dr. Qadeer"},
                domains=["Artificial Intelligence"],
                required_skills=["Python"],
                additional_members_needed=2,
            ),
            x_ownership_key=lead.ownership_key,
            db=self.db,
        )
        hack = routes.create_project(
            data=ProjectCreate(
                owner_id=lead.id,
                title="Softec AI Agent Sprint",
                description="Weekend hackathon build for GIKI Softec competition.",
                project_type=ProjectType.HACKATHON,
                details={"event_name": "Softec", "format": "In-Person"},
                domains=["Artificial Intelligence"],
                required_skills=["Python"],
                additional_members_needed=2,
            ),
            x_ownership_key=lead.ownership_key,
            db=self.db,
        )

        fyp_list = routes.list_projects(project_type=ProjectType.FYP, db=self.db)
        self.assertEqual(fyp_list["total"], 1)
        self.assertEqual(fyp_list["items"][0].id, fyp.id)

        hack_list = routes.list_projects(project_type=ProjectType.HACKATHON, db=self.db)
        self.assertEqual(hack_list["total"], 1)
        self.assertEqual(hack_list["items"][0].id, hack.id)

        # EE student recommended for CS-led IDFYP receives interdisciplinary explanation
        cands = routes.recommend_candidates_for_project(project_id=fyp.id, limit=20, db=self.db)
        self.assertEqual(len(cands), 1)
        self.assertEqual(cands[0].profile_id, ee_student.id)
        self.assertIn("IDFYP", cands[0].explanation)

    def test_fyp_update_and_approval_enforce_capacity(self):
        owner = self._make_profile("Owner", year=4)
        proj = routes.create_project(
            data=ProjectCreate(
                owner_id=owner.id,
                title="Standard 3-Member FYP",
                description="Standard FYP team up to 3 members.",
                project_type=ProjectType.FYP,
                details={"hosting_unit": "FCSE"},
                additional_members_needed=2,
            ),
            x_ownership_key=owner.ownership_key,
            db=self.db,
        )
        # Updating needed to 3 without fourth_member_approved should fail (1+3 = 4)
        with self.assertRaises(HTTPException) as ctx:
            routes.update_project(
                project_id=proj.id,
                data=ProjectUpdate(additional_members_needed=3),
                x_ownership_key=proj.ownership_key,
                db=self.db,
            )
        self.assertEqual(ctx.exception.status_code, 400)

        # Approving 2 members brings team to 3 cleanly
        m1 = self._make_profile("Member 1", year=4)
        m2 = self._make_profile("Member 2", year=3)
        i1 = routes.express_interest(proj.id, InterestCreate(profile_id=m1.id), x_ownership_key=m1.ownership_key, db=self.db)
        i2 = routes.express_interest(proj.id, InterestCreate(profile_id=m2.id), x_ownership_key=m2.ownership_key, db=self.db)
        routes.respond_to_interest(i1.id, InterestRespondRequest(action=InterestStatus.APPROVED), x_ownership_key=proj.ownership_key, db=self.db)
        routes.respond_to_interest(i2.id, InterestRespondRequest(action=InterestStatus.APPROVED), x_ownership_key=proj.ownership_key, db=self.db)
        refreshed = routes.get_project(proj.id, db=self.db)
        self.assertEqual(len(refreshed.members), 3)

    def test_project_feed_posts_likes_replies_and_privacy(self):
        author = self._make_profile("Feed Author", year=4)
        anon = routes.create_profile(
            data=ProfileCreate(
                display_name="Hidden Name",
                email="hidden@giki.edu.pk",
                programme="BS Artificial Intelligence",
                academic_year=3,
                visibility=ProfileVisibility.ANONYMOUS,
            ),
            db=self.db,
        )
        fyp = routes.create_project(
            data=ProjectCreate(
                owner_id=author.id,
                title="Autonomous Campus Shuttle",
                description="FYP autonomous shuttle navigation on campus.",
                project_type=ProjectType.FYP,
                details={"hosting_unit": "FCSE", "is_idfyp": True},
                required_skills=["ROS2", "Python"],
                additional_members_needed=2,
            ),
            x_ownership_key=author.ownership_key,
            db=self.db,
        )

        post = routes.create_feed_post(
            data=FeedPostCreate(
                author_profile_id=author.id,
                project_id=fyp.id,
                project_type=ProjectType.GENERAL,
                post_kind="RECRUITING",
                content="Looking for 2 teammates for our IDFYP Autonomous Shuttle!",
                tags=["#IDFYP", "ROS2"],
            ),
            x_ownership_key=author.ownership_key,
            db=self.db,
        )
        # Linking an FYP project automatically tags the post as FYP
        self.assertEqual(post.project_type, ProjectType.FYP)
        self.assertEqual(post.tags, ["IDFYP", "ROS2"])
        self.assertIsNotNone(post.linked_project)
        self.assertTrue(post.linked_project.is_idfyp)

        # Anonymous student posts & replies without leaking display_name
        anon_post = routes.create_feed_post(
            data=FeedPostCreate(
                author_profile_id=anon.id,
                project_type=ProjectType.RESEARCH,
                post_kind="PITCH",
                content="Exploring graph neural networks for molecular docking.",
                tags=["GNN"],
            ),
            x_ownership_key=anon.ownership_key,
            db=self.db,
        )
        self.assertTrue(anon_post.author_name.startswith("Anonymous Student"))
        self.assertNotIn("Hidden Name", anon_post.author_name)

        # Filter by project_type and tag
        fyp_feed = routes.list_feed_posts(
            project_type=ProjectType.FYP,
            post_kind=None,
            search=None,
            tag="idfyp",
            sort="latest",
            voter_key=None,
            skip=0,
            limit=20,
            db=self.db,
        )
        self.assertEqual(fyp_feed["total"], 1)
        self.assertEqual(fyp_feed["items"][0].id, post.id)

        # Like toggle
        liked = routes.toggle_feed_like(post.id, FeedLikeRequest(voter_key=anon.id), db=self.db)
        self.assertTrue(liked["liked"])
        self.assertEqual(liked["likes_count"], 1)
        unliked = routes.toggle_feed_like(post.id, FeedLikeRequest(voter_key=anon.id), db=self.db)
        self.assertFalse(unliked["liked"])
        self.assertEqual(unliked["likes_count"], 0)

        # Thread reply + reply likes + replies_preview + reply deletion
        rep = routes.create_feed_reply(
            post.id,
            FeedReplyCreate(author_profile_id=anon.id, content="Interested in perception!"),
            x_ownership_key=anon.ownership_key,
            db=self.db,
        )
        self.assertTrue(rep.author_name.startswith("Anonymous Student"))
        replies = routes.list_feed_replies(post.id, db=self.db)
        self.assertEqual(len(replies), 1)
        self.assertEqual(replies[0].likes_count, 0)
        self.assertFalse(replies[0].liked_by_me)

        # Toggle reply like on and check both list_feed_replies and replies_preview
        r_liked = routes.toggle_feed_reply_like(
            rep.id, FeedLikeRequest(voter_key=author.id), db=self.db
        )
        self.assertTrue(r_liked["liked"])
        self.assertEqual(r_liked["likes_count"], 1)

        replies_for_author = routes.list_feed_replies(post.id, voter_key=author.id, db=self.db)
        self.assertEqual(replies_for_author[0].likes_count, 1)
        self.assertTrue(replies_for_author[0].liked_by_me)

        feed_for_author = routes.list_feed_posts(
            project_type=None,
            post_kind=None,
            search=None,
            tag=None,
            sort="latest",
            voter_key=author.id,
            skip=0,
            limit=20,
            db=self.db,
        )
        matched_post = next(item for item in feed_for_author["items"] if item.id == post.id)
        self.assertEqual(matched_post.replies_preview[0].likes_count, 1)
        self.assertTrue(matched_post.replies_preview[0].liked_by_me)

        r_unliked = routes.toggle_feed_reply_like(
            rep.id, FeedLikeRequest(voter_key=author.id), db=self.db
        )
        self.assertFalse(r_unliked["liked"])
        self.assertEqual(r_unliked["likes_count"], 0)

        # Signed-in user can reply/post via author_profile_id="auto" without an existing profile
        core_auth.set_current_user(
            core_auth.AuthUser(
                email="auto.student@gmail.com",
                name="Auto Student",
                expires_at=9_999_999_999,
            )
        )
        try:
            auto_rep = routes.create_feed_reply(
                post.id,
                FeedReplyCreate(author_profile_id="auto", content="Count me in for testing!"),
                x_ownership_key=None,
                db=self.db,
            )
            self.assertEqual(auto_rep.author_name, "Auto Student")
            self.assertEqual(
                len(routes.list_feed_replies(post.id, db=self.db)),
                2,
            )
        finally:
            core_auth.set_current_user(None)

        # Only the reply author can delete their reply
        with self.assertRaises(HTTPException) as ctx_rep:
            routes.delete_feed_reply(rep.id, x_ownership_key=author.ownership_key, db=self.db)
        self.assertEqual(ctx_rep.exception.status_code, 403)
        rep_del = routes.delete_feed_reply(rep.id, x_ownership_key=anon.ownership_key, db=self.db)
        self.assertEqual(rep_del["status"], "deleted")
        self.assertEqual(len(routes.list_feed_replies(post.id, db=self.db)), 1)

        # Only the author can delete their post
        with self.assertRaises(HTTPException) as ctx:
            routes.delete_feed_post(post.id, x_ownership_key=anon.ownership_key, db=self.db)
        self.assertEqual(ctx.exception.status_code, 403)
        deleted = routes.delete_feed_post(post.id, x_ownership_key=author.ownership_key, db=self.db)
        self.assertEqual(deleted["status"], "deleted")

    def test_faculty_phd_ms_contributors_and_auto_project_flows(self):
        """Faculty, MS/PhD scholars, and researchers can create profiles, lead projects, and apply."""
        fac = routes.create_profile(
            data=ProfileCreate(
                display_name="Dr. Usman Ali",
                email="usman.ali@giki.edu.pk",
                contributor_role="FACULTY",
                programme="Computer Science",
                academic_year=0,
                technical_skills=["PyTorch", "NLP"],
                research_interests=["Large Language Models"],
            ),
            db=self.db,
        )
        phd = routes.create_profile(
            data=ProfileCreate(
                display_name="Sana Tariq",
                email="sana.tariq@giki.edu.pk",
                contributor_role="PHD_SCHOLAR",
                programme="Artificial Intelligence",
                academic_year=2,
                technical_skills=["Python", "RAG"],
            ),
            db=self.db,
        )
        self.assertEqual(fac.contributor_role, "FACULTY")
        self.assertEqual(fac.academic_year, 0)

        fac_list = routes.list_profiles(
            contributor_role="FACULTY",
            programme=None,
            academic_year=None,
            skill=None,
            domain=None,
            role=None,
            search=None,
            skip=0,
            limit=20,
            db=self.db,
        )
        self.assertEqual(fac_list["total"], 1)
        self.assertEqual(fac_list["items"][0].id, fac.id)

        # Signed-in user can create a project and apply via owner_id="auto" / profile_id="auto"
        core_auth.set_current_user(
            core_auth.AuthUser(
                email="usman.ali@giki.edu.pk",
                name="Dr. Usman Ali",
                expires_at=9_999_999_999,
            )
        )
        try:
            proj = routes.create_project(
                data=ProjectCreate(
                    owner_id="auto",
                    title="Research Lab: Urdu LLM Benchmarks",
                    description="Faculty-led benchmark suite for Urdu NLP.",
                    project_type=ProjectType.RESEARCH,
                    required_skills=["PyTorch", "RAG"],
                    additional_members_needed=2,
                ),
                x_ownership_key=None,
                db=self.db,
            )
            self.assertEqual(proj.owner_id, fac.id)
        finally:
            core_auth.set_current_user(None)

        core_auth.set_current_user(
            core_auth.AuthUser(
                email="sana.tariq@giki.edu.pk",
                name="Sana Tariq",
                expires_at=9_999_999_999,
            )
        )
        try:
            intr = routes.express_interest(
                proj.id,
                data=InterestCreate(profile_id="auto", proposed_role="PhD Co-Lead"),
                x_ownership_key=None,
                db=self.db,
            )
            self.assertEqual(intr.profile_id, phd.id)
        finally:
            core_auth.set_current_user(None)


if __name__ == "__main__":
    unittest.main()
