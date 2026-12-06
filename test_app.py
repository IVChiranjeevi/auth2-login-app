import re
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from app import create_app
from werkzeug.security import check_password_hash


class AuthenticationTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        database = Path(self.temp_dir.name) / "users.sqlite3"
        self.app = create_app(
            {
                "TESTING": True,
                "SECRET_KEY": "test-secret",
                "DATABASE": str(database),
            }
        )
        self.client = self.app.test_client()

    def tearDown(self):
        self.temp_dir.cleanup()

    def csrf_token(self):
        response = self.client.get("/")
        match = re.search(
            r'name="csrf_token" value="([^"]+)"',
            response.get_data(as_text=True),
        )
        self.assertIsNotNone(match)
        return match.group(1)

    def post_form(self, action, user_id, password, csrf_token=None):
        return self.client.post(
            "/",
            data={
                "action": action,
                "user_id": user_id,
                "password": password,
                "csrf_token": csrf_token or self.csrf_token(),
            },
            follow_redirects=True,
        )

    def test_registration_hashes_password_and_signs_user_in(self):
        response = self.post_form("register", "Person1", "correct-horse")
        self.assertIn(b"Account created. You are now signed in.", response.data)
        self.assertIn(b"person1", response.data)

        with closing(sqlite3.connect(self.app.config["DATABASE"])) as db:
            stored_hash = db.execute(
                "SELECT password_hash FROM users WHERE user_id = ?",
                ("person1",),
            ).fetchone()[0]
        self.assertNotEqual(stored_hash, "correct-horse")
        self.assertTrue(check_password_hash(stored_hash, "correct-horse"))

    def test_duplicate_user_ids_are_rejected_case_insensitively(self):
        self.post_form("register", "Person1", "correct-horse")
        self.client.post("/logout", data={"csrf_token": self.csrf_token()})

        response = self.post_form("register", "PERSON1", "another-password")
        self.assertIn(b"already registered", response.data)

    def test_login_rejects_bad_password_and_accepts_correct_password(self):
        self.post_form("register", "Person1", "correct-horse")
        self.client.post("/logout", data={"csrf_token": self.csrf_token()})

        bad_login = self.post_form("login", "person1", "wrong-password")
        self.assertIn(b"User ID or password is incorrect.", bad_login.data)

        good_login = self.post_form("login", "person1", "correct-horse")
        self.assertIn(b"You are signed in.", good_login.data)
        self.assertIn(b"person1", good_login.data)

    def test_registration_requires_csrf_token(self):
        response = self.client.post(
            "/",
            data={
                "action": "register",
                "user_id": "person1",
                "password": "correct-horse",
            },
            follow_redirects=True,
        )
        self.assertIn(b"Your session expired.", response.data)


if __name__ == "__main__":
    unittest.main()
