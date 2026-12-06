import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from fastapi.testclient import TestClient

from main import create_app


class AuthApiTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = str(Path(self.temp_dir.name) / "users.sqlite3")
        self.app = create_app(
            database_path=self.database_path,
            secret_key="test-secret",
            google_client_id="",
            google_client_secret="",
            cookie_secure=False,
        )
        self.client = TestClient(self.app)

    def tearDown(self):
        self.client.close()
        self.temp_dir.cleanup()

    def csrf_token(self):
        response = self.client.get("/api/auth/check")
        self.assertEqual(response.status_code, 200)
        return response.json()["csrf_token"]

    def test_registration_hashes_password_and_returns_user_session(self):
        response = self.client.post(
            "/api/auth/register",
            json={"user_id": "Person1", "password": "correct-horse"},
            headers={"X-CSRF-Token": self.csrf_token()},
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["user_id"], "person1")

        userinfo = self.client.get("/api/auth/userinfo")
        self.assertEqual(userinfo.status_code, 200)
        self.assertEqual(userinfo.json()["auth_provider"], "local")

        with closing(sqlite3.connect(self.database_path)) as db:
            password_hash = db.execute(
                "SELECT password_hash FROM users WHERE user_id = ?",
                ("person1",),
            ).fetchone()[0]
        self.assertNotEqual(password_hash, "correct-horse")

    def test_login_verifies_password_and_rejects_bad_credentials(self):
        self.client.post(
            "/api/auth/register",
            json={"user_id": "Person1", "password": "correct-horse"},
            headers={"X-CSRF-Token": self.csrf_token()},
        )
        self.client.post(
            "/api/auth/logout",
            headers={"X-CSRF-Token": self.csrf_token()},
        )

        bad_login = self.client.post(
            "/api/auth/login",
            json={"user_id": "person1", "password": "wrong-password"},
            headers={"X-CSRF-Token": self.csrf_token()},
        )
        self.assertEqual(bad_login.status_code, 401)

        good_login = self.client.post(
            "/api/auth/login",
            json={"user_id": "PERSON1", "password": "correct-horse"},
            headers={"X-CSRF-Token": self.csrf_token()},
        )
        self.assertEqual(good_login.status_code, 200)
        self.assertTrue(self.client.get("/api/auth/check").json()["authenticated"])

    def test_csrf_is_required_and_duplicate_registration_conflicts(self):
        no_csrf = self.client.post(
            "/api/auth/register",
            json={"user_id": "person1", "password": "correct-horse"},
        )
        self.assertEqual(no_csrf.status_code, 403)

        token = self.csrf_token()
        payload = {"user_id": "person1", "password": "correct-horse"}
        self.assertEqual(
            self.client.post(
                "/api/auth/register",
                json=payload,
                headers={"X-CSRF-Token": token},
            ).status_code,
            201,
        )
        self.client.post(
            "/api/auth/logout",
            headers={"X-CSRF-Token": self.csrf_token()},
        )
        duplicate = self.client.post(
            "/api/auth/register",
            json={"user_id": "PERSON1", "password": "different-password"},
            headers={"X-CSRF-Token": self.csrf_token()},
        )
        self.assertEqual(duplicate.status_code, 409)

    def test_userinfo_requires_authentication_and_google_requires_configuration(self):
        self.assertEqual(self.client.get("/api/auth/userinfo").status_code, 401)
        check = self.client.get("/api/auth/check")
        self.assertFalse(check.json()["google_sso_enabled"])
        self.assertEqual(
            self.client.get("/api/auth/sso/google/login").status_code,
            503,
        )

    def test_google_identity_links_only_to_existing_local_user(self):
        from api.auth.database import link_google_identity

        self.client.post(
            "/api/auth/register",
            json={"user_id": "person@example.com", "password": "correct-horse"},
            headers={"X-CSRF-Token": self.csrf_token()},
        )
        self.client.post(
            "/api/auth/logout",
            headers={"X-CSRF-Token": self.csrf_token()},
        )
        user_id = link_google_identity(
            self.database_path,
            "google-subject-1",
            "person@example.com",
        )
        self.assertEqual(user_id, "person@example.com")

        with closing(sqlite3.connect(self.database_path)) as db:
            identity_count = db.execute(
                "SELECT COUNT(*) FROM oauth_identities"
            ).fetchone()[0]
        self.assertEqual(identity_count, 1)

    def test_google_is_enabled_when_both_oauth_credentials_are_configured(self):
        configured_app = create_app(
            database_path=str(Path(self.temp_dir.name) / "google.sqlite3"),
            secret_key="test-secret",
            google_client_id="test-client-id",
            google_client_secret="test-client-secret",
            cookie_secure=False,
        )
        with TestClient(configured_app) as client:
            response = client.get("/api/auth/check")
        self.assertTrue(response.json()["google_sso_enabled"])


if __name__ == "__main__":
    unittest.main()
