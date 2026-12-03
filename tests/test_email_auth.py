"""
Tests for Email + Password Authentication, Forgot Password, Reset Password,
and Change Password flows in GIKI Nexus.
"""

from datetime import datetime, timedelta, timezone
import unittest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi import HTTPException

from backend.app.core import auth as core_auth
from backend.app.core.config import settings
from backend.app.database.session import Base, init_db
from backend.app.models.teammates import PasswordResetToken
from backend.app.api.routes import auth as auth_routes


class TestEmailPasswordAuth(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:", echo=False)
        init_db(self.engine)
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        self.db = SessionLocal()
        self._saved_domain = settings.ALLOWED_EMAIL_DOMAIN
        settings.ALLOWED_EMAIL_DOMAIN = ""

    def tearDown(self):
        settings.ALLOWED_EMAIL_DOMAIN = self._saved_domain
        core_auth.set_current_user(None)
        self.db.close()
        Base.metadata.drop_all(bind=self.engine)

    def test_register_login_and_duplicate_rejection(self):
        reg = auth_routes.register_account(
            payload=auth_routes.RegisterRequest(
                name="Test User",
                email="test.user@gmail.com",
                password="Password123!",
            ),
            db=self.db,
        )
        self.assertEqual(reg["email"], "test.user@gmail.com")
        self.assertEqual(reg["name"], "Test User")
        self.assertIn(".", reg["token"])

        # Duplicate registration fails with 409
        with self.assertRaises(HTTPException) as ctx:
            auth_routes.register_account(
                payload=auth_routes.RegisterRequest(
                    name="Test User",
                    email="test.user@gmail.com",
                    password="Password123!",
                ),
                db=self.db,
            )
        self.assertEqual(ctx.exception.status_code, 409)

        # Wrong password rejected
        with self.assertRaises(HTTPException) as bad_ctx:
            auth_routes.login_account(
                payload=auth_routes.LoginRequest(
                    email="test.user@gmail.com",
                    password="WrongPassword!",
                ),
                db=self.db,
            )
        self.assertEqual(bad_ctx.exception.status_code, 401)

        # Correct password succeeds
        logged = auth_routes.login_account(
            payload=auth_routes.LoginRequest(
                email="TEST.USER@gmail.com",
                password="Password123!",
            ),
            db=self.db,
        )
        self.assertEqual(logged["email"], "test.user@gmail.com")

    def test_forgot_and_reset_password_single_use_and_expiry(self):
        auth_routes.register_account(
            payload=auth_routes.RegisterRequest(
                name="Reset User",
                email="reset.me@gmail.com",
                password="OldPassword123",
            ),
            db=self.db,
        )

        # Unknown email returns generic ok without leaking code
        unknown = auth_routes.forgot_password(
            payload=auth_routes.ForgotPasswordRequest(email="nobody@gmail.com"),
            db=self.db,
        )
        self.assertEqual(unknown["status"], "ok")
        self.assertNotIn("dev_reset_code", unknown)

        # Known email returns dev_reset_code when SMTP is unset
        forgot = auth_routes.forgot_password(
            payload=auth_routes.ForgotPasswordRequest(email="reset.me@gmail.com"),
            db=self.db,
        )
        code = forgot.get("dev_reset_code")
        self.assertIsNotNone(code)

        # Wrong code fails
        with self.assertRaises(HTTPException) as bad_code:
            auth_routes.reset_password(
                payload=auth_routes.ResetPasswordRequest(
                    email="reset.me@gmail.com",
                    reset_code="00000000",
                    new_password="NewPassword456",
                ),
                db=self.db,
            )
        self.assertEqual(bad_code.exception.status_code, 400)

        # Correct code resets password
        res = auth_routes.reset_password(
            payload=auth_routes.ResetPasswordRequest(
                email="reset.me@gmail.com",
                reset_code=code,
                new_password="NewPassword456",
            ),
            db=self.db,
        )
        self.assertEqual(res["status"], "password_reset")

        # Old password no longer works, new password works
        with self.assertRaises(HTTPException):
            auth_routes.login_account(
                payload=auth_routes.LoginRequest(email="reset.me@gmail.com", password="OldPassword123"),
                db=self.db,
            )
        logged = auth_routes.login_account(
            payload=auth_routes.LoginRequest(email="reset.me@gmail.com", password="NewPassword456"),
            db=self.db,
        )
        self.assertEqual(logged["email"], "reset.me@gmail.com")

        # Code cannot be reused
        with self.assertRaises(HTTPException):
            auth_routes.reset_password(
                payload=auth_routes.ResetPasswordRequest(
                    email="reset.me@gmail.com",
                    reset_code=code,
                    new_password="AnotherPassword789",
                ),
                db=self.db,
            )

        # Expired code rejected
        forgot2 = auth_routes.forgot_password(
            payload=auth_routes.ForgotPasswordRequest(email="reset.me@gmail.com"),
            db=self.db,
        )
        tok = self.db.query(PasswordResetToken).filter(PasswordResetToken.used_at.is_(None)).first()
        tok.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
        self.db.commit()
        with self.assertRaises(HTTPException) as exp_ctx:
            auth_routes.reset_password(
                payload=auth_routes.ResetPasswordRequest(
                    email="reset.me@gmail.com",
                    reset_code=forgot2["dev_reset_code"],
                    new_password="ExpiredTestPassword",
                ),
                db=self.db,
            )
        self.assertIn("expired", exp_ctx.exception.detail.lower())

    def test_change_password_when_signed_in(self):
        reg = auth_routes.register_account(
            payload=auth_routes.RegisterRequest(
                name="Change User",
                email="change.pw@yahoo.com",
                password="InitialPassword1",
            ),
            db=self.db,
        )
        user = core_auth.verify_session_token(reg["token"])
        core_auth.set_current_user(user)

        with self.assertRaises(HTTPException) as bad_cur:
            auth_routes.change_password(
                payload=auth_routes.ChangePasswordRequest(
                    current_password="WrongCurrentPassword",
                    new_password="UpdatedPassword2",
                ),
                db=self.db,
            )
        self.assertEqual(bad_cur.exception.status_code, 401)

        ok = auth_routes.change_password(
            payload=auth_routes.ChangePasswordRequest(
                current_password="InitialPassword1",
                new_password="UpdatedPassword2",
            ),
            db=self.db,
        )
        self.assertEqual(ok["status"], "password_changed")
        logged = auth_routes.login_account(
            payload=auth_routes.LoginRequest(email="change.pw@yahoo.com", password="UpdatedPassword2"),
            db=self.db,
        )
        self.assertEqual(logged["email"], "change.pw@yahoo.com")


if __name__ == "__main__":
    unittest.main()
