"""
End-to-end HTTP tests for the Teammate Finder workflow additions and GIKI sign-in:
withdraw, auto-close when full, remove/leave, notifications, and session-based ownership.

Runs through the real FastAPI stack (TestClient) against an isolated in-memory DB,
without the app lifespan (no dataset loading or demo seeding).
"""

import time
import unittest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.core import auth
from backend.app.core.config import settings
from backend.app.core.rate_limit import limiter
from backend.app.database.session import Base, get_db
from backend.app.main import app

API = settings.API_V1_PREFIX + "/teammates"


class _Base(unittest.TestCase):
    def setUp(self):
        engine = create_engine(
            "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
        )
        Base.metadata.create_all(bind=engine)
        Session = sessionmaker(bind=engine, autocommit=False, autoflush=False)

        def override_db():
            db = Session()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = override_db
        self._saved = {
            k: getattr(settings, k)
            for k in ("RATE_LIMIT_ENABLED", "GOOGLE_CLIENT_ID", "ALLOWED_EMAIL_DOMAIN", "REQUIRE_SIGN_IN")
        }
        settings.RATE_LIMIT_ENABLED = False
        settings.GOOGLE_CLIENT_ID = ""
        settings.ALLOWED_EMAIL_DOMAIN = "giki.edu.pk"
        settings.REQUIRE_SIGN_IN = False
        self._saved_fetcher = auth.tokeninfo_fetcher
        self.client = TestClient(app)

    def tearDown(self):
        app.dependency_overrides.pop(get_db, None)
        for k, v in self._saved.items():
            setattr(settings, k, v)
        auth.tokeninfo_fetcher = self._saved_fetcher
        limiter.reset()

    # helpers -------------------------------------------------------------
    def profile(self, name, email=None, headers=None):
        r = self.client.post(f"{API}/profiles", json={
            "display_name": name,
            "email": email or name.lower().replace(" ", ".") + "@giki.edu.pk",
            "programme": "BS CS", "academic_year": 3, "technical_skills": ["Python"],
        }, headers=headers or {})
        self.assertEqual(r.status_code, 201, r.text)
        return r.json()

    def project(self, owner, needed=1):
        r = self.client.post(f"{API}/projects", json={
            "owner_id": owner["id"], "title": "Rover", "description": "Autonomous rover project",
            "additional_members_needed": needed,
        }, headers={"X-Ownership-Key": owner["ownership_key"]})
        self.assertEqual(r.status_code, 201, r.text)
        return r.json()

    def apply(self, project, applicant):
        r = self.client.post(f"{API}/projects/{project['id']}/interest",
                             json={"profile_id": applicant["id"]},
                             headers={"X-Ownership-Key": applicant["ownership_key"]})
        self.assertEqual(r.status_code, 201, r.text)
        return r.json()

    def respond(self, project, interest, action):
        return self.client.post(f"{API}/interests/{interest['id']}/respond", json={"action": action},
                                headers={"X-Ownership-Key": project["ownership_key"]})

    def notifications(self, prof, key=None):
        r = self.client.get(f"{API}/profiles/{prof['id']}/notifications",
                            headers={"X-Ownership-Key": key or prof["ownership_key"]})
        self.assertEqual(r.status_code, 200, r.text)
        return r.json()


class TestWorkflow(_Base):
    def test_withdraw_pending_interest(self):
        owner, applicant = self.profile("Owner A"), self.profile("Applicant A")
        proj = self.project(owner)
        interest = self.apply(proj, applicant)

        # Only the applicant can withdraw
        r = self.client.post(f"{API}/interests/{interest['id']}/withdraw",
                             headers={"X-Ownership-Key": proj["ownership_key"]})
        self.assertEqual(r.status_code, 403)
        r = self.client.post(f"{API}/interests/{interest['id']}/withdraw",
                             headers={"X-Ownership-Key": applicant["ownership_key"]})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["status"], "WITHDRAWN")

        # Can't withdraw twice, owner can't approve a withdrawn request
        r = self.client.post(f"{API}/interests/{interest['id']}/withdraw",
                             headers={"X-Ownership-Key": applicant["ownership_key"]})
        self.assertEqual(r.status_code, 400)
        self.assertEqual(self.respond(proj, interest, "APPROVED").status_code, 400)

        # Applicant may apply again afterwards
        self.apply(proj, applicant)

        kinds = [n["kind"] for n in self.notifications(owner)["items"]]
        self.assertIn("INTEREST_WITHDRAWN", kinds)

    def test_project_auto_closes_when_full(self):
        owner = self.profile("Owner B")
        a, b = self.profile("Member One"), self.profile("Member Two")
        proj = self.project(owner, needed=1)
        ia, ib = self.apply(proj, a), self.apply(proj, b)

        self.assertEqual(self.respond(proj, ia, "APPROVED").status_code, 200)
        got = self.client.get(f"{API}/projects/{proj['id']}").json()
        self.assertEqual(got["status"], "CLOSED")
        self.assertEqual(got["additional_members_needed"], 0)

        # A full project can't take more approvals or applications
        self.assertEqual(self.respond(proj, ib, "APPROVED").status_code, 400)
        c = self.profile("Late Applicant")
        r = self.client.post(f"{API}/projects/{proj['id']}/interest", json={"profile_id": c["id"]},
                             headers={"X-Ownership-Key": c["ownership_key"]})
        self.assertEqual(r.status_code, 400)

        self.assertIn("PROJECT_FILLED", [n["kind"] for n in self.notifications(owner)["items"]])

    def test_owner_removes_member_and_member_leaves(self):
        owner = self.profile("Owner C")
        a, b = self.profile("Removed Member"), self.profile("Leaving Member")
        proj = self.project(owner, needed=3)
        for p in (a, b):
            self.respond(proj, self.apply(proj, p), "APPROVED")

        # A third party can't remove anyone
        stranger = self.profile("Stranger")
        r = self.client.delete(f"{API}/projects/{proj['id']}/members/{a['id']}",
                               headers={"X-Ownership-Key": stranger["ownership_key"]})
        self.assertEqual(r.status_code, 403)

        # Owner removes A
        r = self.client.delete(f"{API}/projects/{proj['id']}/members/{a['id']}",
                               headers={"X-Ownership-Key": proj["ownership_key"]})
        self.assertEqual(r.status_code, 200, r.text)
        self.assertNotIn(a["id"], [m["profile_id"] for m in r.json()["members"]])
        self.assertEqual(r.json()["additional_members_needed"], 2)

        # B leaves with their own key
        r = self.client.delete(f"{API}/projects/{proj['id']}/members/{b['id']}",
                               headers={"X-Ownership-Key": b["ownership_key"]})
        self.assertEqual(r.status_code, 200, r.text)

        # Owner can't be removed; non-member gives 404
        r = self.client.delete(f"{API}/projects/{proj['id']}/members/{owner['id']}",
                               headers={"X-Ownership-Key": proj["ownership_key"]})
        self.assertEqual(r.status_code, 400)
        r = self.client.delete(f"{API}/projects/{proj['id']}/members/{a['id']}",
                               headers={"X-Ownership-Key": proj["ownership_key"]})
        self.assertEqual(r.status_code, 404)

        self.assertIn("MEMBER_REMOVED", [n["kind"] for n in self.notifications(a)["items"]])
        self.assertIn("MEMBER_LEFT", [n["kind"] for n in self.notifications(owner)["items"]])

    def test_notifications_flow_and_privacy(self):
        owner, applicant = self.profile("Owner D"), self.profile("Applicant D")
        proj = self.project(owner, needed=2)
        interest = self.apply(proj, applicant)

        inbox = self.notifications(owner)
        self.assertEqual(inbox["unread_count"], 1)
        self.assertEqual(inbox["items"][0]["kind"], "INTEREST_RECEIVED")
        self.assertIn("Applicant D", inbox["items"][0]["message"])

        # Someone else's key can't read it
        r = self.client.get(f"{API}/profiles/{owner['id']}/notifications",
                            headers={"X-Ownership-Key": applicant["ownership_key"]})
        self.assertEqual(r.status_code, 403)

        self.respond(proj, interest, "REJECTED")
        self.assertEqual(self.notifications(applicant)["items"][0]["kind"], "INTEREST_REJECTED")

        r = self.client.post(f"{API}/profiles/{owner['id']}/notifications/read", json={},
                             headers={"X-Ownership-Key": owner["ownership_key"]})
        self.assertEqual(r.json()["marked_read"], 1)
        self.assertEqual(self.notifications(owner)["unread_count"], 0)


class TestGikiSignIn(_Base):
    def enable_auth(self, claims_for):
        settings.GOOGLE_CLIENT_ID = "test-client.apps.googleusercontent.com"
        auth.tokeninfo_fetcher = claims_for

    @staticmethod
    def claims(email, hd="giki.edu.pk", aud="test-client.apps.googleusercontent.com", verified="true"):
        return {
            "aud": aud, "iss": "https://accounts.google.com", "exp": str(int(time.time()) + 600),
            "email": email, "email_verified": verified, "hd": hd, "name": email.split("@")[0],
        }

    def sign_in(self, email):
        r = self.client.post(f"{settings.API_V1_PREFIX}/auth/google", json={"credential": email + "-credential"})
        self.assertEqual(r.status_code, 200, r.text)
        return {"Authorization": f"Bearer {r.json()['token']}"}

    def test_config_reports_disabled_by_default(self):
        r = self.client.get(f"{settings.API_V1_PREFIX}/auth/config").json()
        self.assertFalse(r["enabled"])
        r = self.client.post(f"{settings.API_V1_PREFIX}/auth/google", json={"credential": "x" * 20})
        self.assertEqual(r.status_code, 503)

    def test_rejects_wrong_domain_audience_and_unverified(self):
        cases = {
            "gmail": self.claims("someone@gmail.com", hd=""),
            "aud": self.claims("u1234@giki.edu.pk", aud="other-app"),
            "unverified": self.claims("u1234@giki.edu.pk", verified="false"),
        }
        for name, claims in cases.items():
            self.enable_auth(lambda _c, claims=claims: claims)
            r = self.client.post(f"{settings.API_V1_PREFIX}/auth/google", json={"credential": "c" * 20})
            self.assertEqual(r.status_code, 401, name)

    def test_signed_in_owner_acts_without_keys(self):
        self.enable_auth(lambda cred: self.claims(cred.replace("-credential", "")))
        me = self.sign_in("u2021001@giki.edu.pk")

        # Profile created while signed in is bound to the verified email
        prof = self.profile("Signed In", email="someone.else@giki.edu.pk", headers=me)
        r = self.client.get(f"{settings.API_V1_PREFIX}/auth/me", headers=me).json()
        self.assertEqual(r["email"], "u2021001@giki.edu.pk")
        self.assertEqual([p["id"] for p in r["profiles"]], [prof["id"]])

        # Create a project and read notifications with only the session
        r = self.client.post(f"{API}/projects", json={
            "owner_id": prof["id"], "title": "Session Project", "description": "Made while signed in",
        }, headers=me)
        self.assertEqual(r.status_code, 201, r.text)
        r = self.client.get(f"{API}/profiles/{prof['id']}/notifications", headers=me)
        self.assertEqual(r.status_code, 200)

        # A different signed-in student can't act on it
        other = self.sign_in("u2021002@giki.edu.pk")
        r = self.client.get(f"{API}/profiles/{prof['id']}/notifications", headers=other)
        self.assertEqual(r.status_code, 403)

    def test_tampered_or_expired_session_is_ignored(self):
        self.enable_auth(lambda cred: self.claims(cred.replace("-credential", "")))
        prof = self.profile("Key Holder", email="u2021003@giki.edu.pk")
        good = self.sign_in("u2021003@giki.edu.pk")["Authorization"]
        tampered = good[:-3] + ("AAA" if not good.endswith("AAA") else "BBB")
        r = self.client.get(f"{API}/profiles/{prof['id']}/notifications", headers={"Authorization": tampered})
        self.assertEqual(r.status_code, 403)

        token, _ = auth.issue_session_token("u2021003@giki.edu.pk", "x", now=time.time() - 10 * 24 * 3600)
        r = self.client.get(f"{API}/profiles/{prof['id']}/notifications",
                            headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(r.status_code, 403)

    def test_require_sign_in_blocks_anonymous_profile_creation(self):
        self.enable_auth(lambda cred: self.claims(cred.replace("-credential", "")))
        settings.REQUIRE_SIGN_IN = True
        r = self.client.post(f"{API}/profiles", json={
            "display_name": "No Session", "email": "x@giki.edu.pk", "programme": "BS CS", "academic_year": 1,
        })
        self.assertEqual(r.status_code, 401)


if __name__ == "__main__":
    unittest.main()
