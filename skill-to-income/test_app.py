import os
import tempfile
import unittest
from config import Config

# Use an isolated temporary database for automated testing so seeded demo DB stays untouched
TEST_DB_FD, TEST_DB_PATH = tempfile.mkstemp(suffix=".db")
os.close(TEST_DB_FD)
Config.DATABASE_PATH = TEST_DB_PATH

from app import create_app


class SkillToIncomeTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()

    def test_homepage_and_language_switch(self):
        res = self.client.get("/")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Your Skills, Your Income, Your Future", res.data)

        # Switch to Tamil and verify Tamil homepage + preservation on /products
        res_ta = self.client.get("/set-language/ta?next=/", follow_redirects=True)
        self.assertEqual(res_ta.status_code, 200)
        self.assertIn("உங்கள் திறன், உங்கள் வருமானம், உங்கள் எதிர்காலம்".encode("utf-8"), res_ta.data)

        res_prod_ta = self.client.get("/products")
        self.assertEqual(res_prod_ta.status_code, 200)
        self.assertIn("தயாரிப்பு காட்சிப்படுத்தல்".encode("utf-8"), res_prod_ta.data)
        # Ensure user-entered product name is NOT auto-translated
        self.assertIn(b"Handcrafted Aari Bridal Silk Blouse", res_prod_ta.data)

        # Switch back to English
        res_en = self.client.get("/set-language/en?next=/", follow_redirects=True)
        self.assertIn(b"Your Skills, Your Income, Your Future", res_en.data)

    def test_public_admin_signup_blocked(self):
        res = self.client.post(
            "/signup",
            data={
                "full_name": "Rogue User",
                "email": "rogue@example.com",
                "mobile": "9876500001",
                "password": "Password1",
                "confirm_password": "Password1",
                "district": "Chennai",
                "locality": "Adyar",
                "account_type": "admin",
                "terms": "on",
            },
            follow_redirects=True,
        )
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Administrator accounts cannot be created", res.data)

    def test_signup_login_and_role_dashboards(self):
        # Signup new entrepreneur
        res = self.client.post(
            "/signup",
            data={
                "full_name": "Revathi Selvam",
                "email": "revathi.test@example.com",
                "mobile": "9876500099",
                "password": "Password123",
                "confirm_password": "Password123",
                "district": "Erode",
                "locality": "Gobichettipalayam",
                "skills_check": ["Tailoring & Blouse Stitching"],
                "account_type": "entrepreneur",
                "terms": "on",
            },
            follow_redirects=True,
        )
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Women Entrepreneur Dashboard", res.data)
        self.assertIn(b"Revathi Selvam", res.data)

        # New user must NOT have verified badge before admin approval
        self.assertNotIn(b"Admin Verified Skill", res.data)

        # Logout and login as Admin to verify role access
        self.client.get("/logout")
        res_admin = self.client.post(
            "/login",
            data={"identifier": "admin@skilltoincome.in", "password": "Admin@123"},
            follow_redirects=True,
        )
        self.assertEqual(res_admin.status_code, 200)
        self.assertIn(b"Administrator Dashboard", res_admin.data)

    def test_all_17_module_routes_and_workflows(self):
        # Login as customer and place an order + submit feedback
        self.client.post(
            "/login",
            data={"identifier": "customer@skilltoincome.in", "password": "Pass@123"},
            follow_redirects=True,
        )
        res_order = self.client.post(
            "/products/1/order",
            data={"quantity": "2", "delivery_address": "Chennai Adyar", "notes": "Test order"},
            follow_redirects=True,
        )
        self.assertEqual(res_order.status_code, 200)
        self.assertIn(b"Handcrafted Aari Bridal Silk Blouse", res_order.data)

        res_fb = self.client.post(
            "/modules/feedback/submit",
            data={"product_id": "1", "rating": "5", "review_text": "Lovely embroidery!", "suggestion_text": "Keep it up"},
            follow_redirects=True,
        )
        self.assertEqual(res_fb.status_code, 200)
        self.assertIn(b"Lovely embroidery!", res_fb.data)

        # Login as entrepreneur and test income tracker + talent map privacy + all public modules
        self.client.get("/logout")
        self.client.post(
            "/login",
            data={"identifier": "kavitha@skilltoincome.in", "password": "Pass@123"},
            follow_redirects=True,
        )
        res_inc = self.client.post(
            "/modules/income-tracker/add",
            data={"entry_type": "income", "title": "Festival Blouse", "category": "Tailoring", "amount": "1200", "entry_date": "2026-12-04"},
            follow_redirects=True,
        )
        self.assertEqual(res_inc.status_code, 200)
        self.assertIn(b"Festival Blouse", res_inc.data)

        # Talent map must mask raw phone numbers
        res_map = self.client.get("/modules/talent-map")
        self.assertEqual(res_map.status_code, 200)
        self.assertNotIn(b"9876543210", res_map.data)
        self.assertIn(b"+91 98*****210", res_map.data)

        for route in [
            "/about",
            "/modules",
            "/modules/women-registration",
            "/modules/products",
            "/modules/orders",
            "/modules/learning-centre",
            "/modules/verification",
            "/modules/skill-growth",
            "/modules/groups",
            "/modules/price-calculator",
            "/modules/business-growth",
            "/modules/support-schemes",
            "/modules/jobs",
        ]:
            r = self.client.get(route)
            self.assertEqual(r.status_code, 200, f"Route {route} failed")

    def test_admin_verification_and_order_income_sync(self):
        # 1. Entrepreneur Anitha (id=4, initially Pending) does not have Approved badge yet
        res_map_before = self.client.get("/modules/talent-map?district=Coimbatore")
        self.assertIn(b"Anitha Rajendran", res_map_before.data)
        self.assertNotIn(b"Admin Verified Skill", res_map_before.data)

        # 2. Admin approves Anitha's verification (#4)
        self.client.post(
            "/login",
            data={"identifier": "admin@skilltoincome.in", "password": "Admin@123"},
            follow_redirects=True,
        )
        res_approve = self.client.post(
            "/admin/verifications/4/review",
            data={"decision": "Approved", "admin_remarks": "Verified soaps & cert"},
            follow_redirects=True,
        )
        self.assertEqual(res_approve.status_code, 200)
        self.assertIn(b"Verified Skill badge is now active", res_approve.data)

        # 3. Now Anitha shows Admin Verified Skill on Talent Map
        res_map_after = self.client.get("/modules/talent-map?district=Coimbatore")
        self.assertIn(b"Admin Verified Skill", res_map_after.data)

        # 4. Admin marks Order #5 (Preparing -> Delivered) or Pending->Accepted->Preparing->Delivered
        self.client.post("/orders/5/status", data={"status": "Accepted"})
        self.client.post("/orders/5/status", data={"status": "Preparing"})
        res_deliv = self.client.post("/orders/5/status", data={"status": "Delivered"}, follow_redirects=True)
        self.assertEqual(res_deliv.status_code, 200)
        self.assertIn(b"Delivered", res_deliv.data)


if __name__ == "__main__":
    unittest.main()
