"""Accounts and sessions against a throwaway SQLite file."""
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tarang"))

import store   # noqa: E402
import users   # noqa: E402


class AccountsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self._saved = (store.SQLITE_PATH, store.DSN, store._backend)
        store.SQLITE_PATH = os.path.join(self.tmp.name, "test.db")
        store.DSN = ""                    # never touch a developer's MySQL
        store._backend = None
        users.init_db()

    def tearDown(self):
        store.SQLITE_PATH, store.DSN, store._backend = self._saved
        self.tmp.cleanup()

    def signup(self, **kw):
        d = {"name": "Duty Officer", "email": "Officer@Example.org", "password": "longenough1",
             "state": "Kerala", "district": "Wayanad"}
        d.update(kw)
        return users.signup(d)

    def test_signup_login_session_logout(self):
        res, err = self.signup()
        self.assertIsNone(err)
        self.assertEqual(res["user"]["email"], "officer@example.org")
        self.assertNotIn("password_hash", res["user"])
        self.assertEqual(users.me(res["token"])["name"], "Duty Officer")

        again, err = users.login("OFFICER@example.org", "longenough1")
        self.assertIsNone(err)
        self.assertNotEqual(again["token"], res["token"])

        users.logout(res["token"])
        self.assertIsNone(users.me(res["token"]))
        self.assertIsNotNone(users.me(again["token"]))

    def test_rejections(self):
        self.assertEqual(self.signup(name="x")[1], "Name is required.")
        self.assertEqual(self.signup(email="not-an-email")[1], "A valid email address is required.")
        self.assertEqual(self.signup(password="short")[1], "Password must be at least 8 characters.")
        self.signup()
        self.assertEqual(self.signup()[1], "An account with this email already exists.")
        self.assertEqual(users.login("officer@example.org", "wrong-password")[1],
                         "Email or password is incorrect.")
        self.assertIsNone(users.me("no-such-token"))
        self.assertIsNone(users.me(None))

    def test_unknown_role_falls_back_and_profile_sets_coverage(self):
        res, _ = self.signup(role="Supreme Commander")
        self.assertEqual(res["user"]["role"], users.ROLES[0])
        self.assertEqual(res["user"]["coverage_set"], 0)
        u = users.update_profile(res["user"]["id"], {"state": "Assam", "district": "Dhemaji "})
        self.assertEqual((u["state"], u["district"], u["coverage_set"]), ("Assam", "Dhemaji", 1))


if __name__ == "__main__":
    unittest.main()
