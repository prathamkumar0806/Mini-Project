import re
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from PIL import Image

_ORIGINAL_TEST_DB_ENV = os.environ.get("GRAMSETU_DB_PATH")
_TEST_DIR = tempfile.TemporaryDirectory(prefix="gramsetu-tests-")
os.environ["GRAMSETU_DB_PATH"] = str(Path(_TEST_DIR.name) / "test.db")
os.environ["GRAMSETU_DEMO_MODE"] = "1"
os.environ["GRAMSETU_DEMO_STUDENT_PASSWORD"] = "student-fixture-password"
os.environ["GRAMSETU_DEMO_MENTOR_PASSWORD"] = "mentor-fixture-password"
os.environ["GRAMSETU_ADMIN_BOOTSTRAP_PASSWORD"] = "admin-fixture-password"

import app as gramsetu


class GramSetuWorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.previous_db_path = gramsetu.DB_PATH
        cls.temp_dir = _TEST_DIR
        gramsetu.init_db()
        gramsetu.init_db()
        gramsetu.app.config.update(TESTING=True, WTF_CSRF_ENABLED=False)

    @classmethod
    def tearDownClass(cls):
        gramsetu.DB_PATH = cls.previous_db_path
        cls.temp_dir.cleanup()
        if _ORIGINAL_TEST_DB_ENV is None:
            os.environ.pop("GRAMSETU_DB_PATH", None)
        else:
            os.environ["GRAMSETU_DB_PATH"] = _ORIGINAL_TEST_DB_ENV

    def setUp(self):
        self.client = gramsetu.app.test_client()

    def csrf(self, path="/login"):
        response = self.client.get(path)
        match = re.search(rb'name="csrf_token" value="([^"]+)"', response.data)
        self.assertIsNotNone(match, path)
        return match.group(1).decode()

    def login(self, email, password):
        token = self.csrf("/login")
        response = self.client.post("/login", data={"csrf_token": token, "email": email, "password": password})
        self.assertEqual(response.status_code, 302)
        return response

    def test_public_and_protected_routes(self):
        for path in ("/", "/login", "/register", "/help"):
            self.assertEqual(self.client.get(path).status_code, 200, path)
        for path in ("/student/dashboard", "/student/assessment", "/mentor/dashboard", "/admin/dashboard"):
            self.assertEqual(self.client.get(path).status_code, 302, path)

    def test_student_registration(self):
        response = self.client.post("/register", data={
            "csrf_token": self.csrf("/register"), "full_name": "Nila Demo", "email": "nila-test@example.in",
            "password": "student-fixture-password", "confirm_password": "student-fixture-password", "role": "Student", "village_town": "A local town",
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.location, "/student/onboarding")

    def test_final_product_routes_and_role_specific_login(self):
        for path in ("/login/student", "/login/mentor", "/login/admin", "/mentor/apply"):
            self.assertEqual(self.client.get(path).status_code, 200, path)
        self.login("aarav@student.in", "student-fixture-password")
        for path in ("/student/onboarding", "/student/academy", "/student/academy/python-first-steps", "/student/assistant", "/student/accessibility-simulator", "/student/careers"):
            self.assertEqual(self.client.get(path).status_code, 200, path)
        wrong_portal = gramsetu.app.test_client()
        response = wrong_portal.post("/login/mentor", data={"csrf_token": self.csrf_for(wrong_portal, "/login/mentor"), "email": "aarav@student.in", "password": "student-fixture-password"})
        self.assertEqual(response.status_code, 200)
        with wrong_portal.session_transaction() as session:
            self.assertNotIn("user_id", session)

    def test_mentor_application_requires_admin_approval(self):
        application_client = gramsetu.app.test_client()
        data = {"csrf_token": self.csrf_for(application_client, "/mentor/apply"), "full_name": "Review Mentor", "email": "review-mentor@example.in", "password": "strong-demo-pass", "expertise": "Teaching", "preferred_languages": "Hindi", "availability": "Weekly", "max_students": "3", "background": "I have helped local learners with study groups for two years.", "motivation": "I want to help learners explore practical skills and steady next steps."}
        response = application_client.post("/mentor/apply", data=data)
        self.assertEqual(response.status_code, 302)
        conn = gramsetu.get_db_connection()
        application = conn.execute("SELECT id FROM mentor_applications WHERE email=?", (data["email"],)).fetchone()
        self.assertIsNotNone(application)
        self.assertIsNone(conn.execute("SELECT id FROM users WHERE email=?", (data["email"],)).fetchone())
        conn.close()
        admin = gramsetu.app.test_client()
        response = admin.post("/login/admin", data={"csrf_token": self.csrf_for(admin, "/login/admin"), "email": "admin@gramsetu.org", "password": "admin-fixture-password"})
        self.assertEqual(response.status_code, 302)
        response = admin.post(f"/admin/mentor_applications/{application['id']}/review", data={"csrf_token": self.csrf_for(admin, "/admin/dashboard"), "action": "approve"})
        self.assertEqual(response.status_code, 302)
        conn = gramsetu.get_db_connection()
        user = conn.execute("SELECT role FROM users WHERE email=?", (data["email"],)).fetchone()
        self.assertEqual(user["role"], "Mentor")
        conn.close()

    def test_ticket_sync_reply_and_notification(self):
        self.login("aarav@student.in", "student-fixture-password")
        response = self.client.post("/tickets", data={
            "csrf_token": self.csrf("/tickets"), "subject": "Resource access", "body": "I need help finding a low-data learning resource.",
        })
        self.assertEqual(response.status_code, 302)
        conn = gramsetu.get_db_connection()
        ticket = conn.execute("SELECT id FROM tickets WHERE subject='Resource access' ORDER BY id DESC LIMIT 1").fetchone()
        self.assertIsNotNone(conn.execute("SELECT id FROM support_tickets WHERE id=?", (ticket["id"],)).fetchone())
        conn.close()
        admin = gramsetu.app.test_client()
        admin.post("/login", data={"csrf_token": self.csrf_for(admin, "/login"), "email": "admin@gramsetu.org", "password": "admin-fixture-password"})
        response = admin.post(f"/tickets/{ticket['id']}/reply", data={
            "csrf_token": self.csrf_for(admin, "/tickets"), "admin_reply": "Please check the resources page for offline notes.",
        })
        self.assertEqual(response.status_code, 302)
        conn = gramsetu.get_db_connection()
        self.assertEqual(conn.execute("SELECT count(*) FROM ticket_replies WHERE ticket_id=?", (ticket["id"],)).fetchone()[0], 1)
        self.assertGreaterEqual(conn.execute("SELECT count(*) FROM notifications WHERE user_id=(SELECT id FROM users WHERE email='aarav@student.in')").fetchone()[0], 1)
        conn.close()

    def test_student_tools_and_csrf(self):
        self.login("aarav@student.in", "student-fixture-password")
        for path in ("/student/dashboard", "/student/assessment", "/student/careers", "/student/resources", "/student/portfolio", "/profile", "/tickets"):
            self.assertEqual(self.client.get(path).status_code, 200, path)
        self.assertEqual(self.client.get("/mentor/dashboard").status_code, 403)
        challenge_id = gramsetu.get_db_connection().execute("SELECT id FROM career_challenges LIMIT 1").fetchone()[0]
        token = self.csrf("/student/careers")
        response = self.client.post(f"/student/challenge/{challenge_id}/complete", data={
            "csrf_token": token, "reflection": "I learned to split a project into small steps.", "evidence_description": "A paper sketch"
        })
        self.assertEqual(response.status_code, 302)
        conn = gramsetu.get_db_connection()
        self.assertEqual(conn.execute("SELECT count(*) FROM challenge_submissions").fetchone()[0], 1)
        self.assertEqual(conn.execute("SELECT count(*) FROM student_portfolio").fetchone()[0], 1)
        self.assertGreaterEqual(conn.execute("SELECT count(*) FROM learning_resources").fetchone()[0], 1)
        conn.close()
        rejected = self.client.post("/student/post_doubt", data={"doubt_text": "missing token"})
        self.assertEqual(rejected.status_code, 400)

    def test_mentor_and_admin_authorization(self):
        self.login("ramesh.mentor@gramsetu.org", "mentor-fixture-password")
        self.assertEqual(self.client.get("/mentor/dashboard").status_code, 200)
        self.assertEqual(self.client.get("/admin/dashboard").status_code, 403)
        self.client.post("/logout", data={"csrf_token": self.csrf("/mentor/dashboard")})
        self.login("admin@gramsetu.org", "admin-fixture-password")
        self.assertEqual(self.client.get("/admin/dashboard").status_code, 200)
        self.assertEqual(self.client.get("/student/dashboard").status_code, 403)

    def test_assessment_roadmap_offline_and_mentor_reply(self):
        self.login("aarav@student.in", "student-fixture-password")
        data = {
            "csrf_token": self.csrf("/student/assessment"), "age": "17", "village_town": "Barabanki Block, UP",
            "location_type": "Rural", "education_level": "Class 11-12", "language_comfort": "Regional Language",
            "device_access": "Smartphone", "internet_tier": "2G/3G Intermittent", "study_hours": "10",
        }
        data.update({f"q{i}": "8" for i in range(1, 13)})
        self.assertEqual(self.client.post("/student/assessment", data=data).status_code, 302)
        conn = gramsetu.get_db_connection()
        assessment = conn.execute("SELECT * FROM assessments WHERE user_id=(SELECT id FROM users WHERE email='aarav@student.in') ORDER BY id DESC LIMIT 1").fetchone()
        self.assertIsNotNone(assessment["aptitude_score"])
        self.assertIsNotNone(assessment["feasibility_score"])
        self.assertEqual(conn.execute("SELECT count(*) FROM roadmap_tasks WHERE assessment_id=?", (assessment["id"],)).fetchone()[0], 4)
        conn.close()
        packet = self.client.get("/student/offline_packet")
        self.assertEqual(packet.status_code, 200)
        self.assertIn("attachment", packet.headers.get("Content-Disposition", ""))
        doubt_token = self.csrf("/student/dashboard")
        self.assertEqual(self.client.post("/student/post_doubt", data={"csrf_token": doubt_token, "category": "Career Guidance", "doubt_text": "What is one local first step I can try?"}).status_code, 302)
        conn = gramsetu.get_db_connection()
        doubt = conn.execute("SELECT id FROM student_doubts WHERE student_id=(SELECT id FROM users WHERE email='aarav@student.in') ORDER BY id DESC LIMIT 1").fetchone()
        conn.close()
        mentor = gramsetu.app.test_client()
        token = self.csrf_for(mentor, "/login")
        mentor.post("/login", data={"csrf_token": token, "email": "ramesh.mentor@gramsetu.org", "password": "mentor-fixture-password"})
        reply_token = self.csrf_for(mentor, "/mentor/dashboard")
        response = mentor.post(f"/mentor/reply_doubt/{doubt['id']}", data={"csrf_token": reply_token, "mentor_reply": "Start by listing one local question to investigate."})
        self.assertEqual(response.status_code, 302)

    @staticmethod
    def csrf_for(client, path):
        response = client.get(path)
        match = re.search(rb'name="csrf_token" value="([^\"]+)"', response.data)
        if not match:
            raise AssertionError(f"CSRF field missing from {path}")
        return match.group(1).decode()

    def test_database_migration_tables_and_seed_accounts(self):
        conn = sqlite3.connect(gramsetu.DB_PATH)
        tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        for table in ("users", "assessments", "mentoring_sessions", "roadmap_tasks", "student_doubts", "career_challenges", "challenge_submissions", "student_portfolio", "learning_resources", "notifications", "mentor_assignments", "assessment_drafts", "support_tickets", "ticket_replies"):
            self.assertIn(table, tables)
        self.assertEqual(conn.execute("SELECT count(*) FROM users WHERE email LIKE '%@student.in'").fetchone()[0], 5)
        conn.close()

    def test_local_photographs_fonts_and_brand_assets(self):
        for name in ("hero_mentoring.webp", "community_learning.webp", "classroom_learning.webp"):
            path = Path(gramsetu.BASE_DIR) / "static" / "images" / name
            with Image.open(path) as image:
                self.assertEqual(image.format, "WEBP")
                self.assertGreater(image.width, 600)
        for name in ("plus-jakarta-sans-latin.woff2", "dm-sans-latin.woff2", "OFL-DM-Sans.txt", "OFL-Plus-Jakarta-Sans.txt"):
            self.assertTrue((Path(gramsetu.BASE_DIR) / "static" / "fonts" / name).is_file(), name)
        for name in ("logo.svg", "logo-mark.svg", "logo-light.svg", "favicon.svg"):
            self.assertTrue((Path(gramsetu.BASE_DIR) / "static" / "images" / name).is_file(), name)


if __name__ == "__main__":
    unittest.main()
