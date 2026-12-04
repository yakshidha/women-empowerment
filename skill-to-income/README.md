# Skill-to-Income – Women Empowerment Platform

**Tagline:** *"Your Skills, Your Income, Your Future"*

A complete, responsive, bilingual (**English & தமிழ்**) web platform built with **Python Flask**, **SQLite**, **HTML5**, **CSS3**, and **Vanilla JavaScript** to help women in rural and semi-urban areas of Tamil Nadu convert their existing skills into sustainable income.

---

## Key Features & All 17 Modules

1. **Home Page** – Live stats, featured entrepreneurs, popular products, 5-step How It Works (`Register → Showcase Skills → Connect with Customers → Earn → Grow`), benefits, and contact desk.
2. **Login Page** – Email or mobile login, show/hide password, remember me, password reset modal, input validation, and 1-click demo quick-fill.
3. **Sign Up & Account Creation** – Validates 10-digit mobile numbers, password match, TN district & locality, skills, T&C, and **strictly blocks public administrator registration**.
4. **Women Registration Module** – Full entrepreneur profile creation, work experience, skills, bio, and profile photo upload.
5. **Product Showcase Module** – Product upload with image, category, price, search & district/category/verified filters, product detail view, and customer order request.
6. **Nearby Women Talent Map** – Interactive Tamil Nadu SVG district map with clickable district pins, locality & skill search, **masked phone/email privacy protection**, and safe in-platform inquiry messaging.
7. **Order Management Module** – Full order lifecycle (`Pending → Accepted → Preparing → Delivered` or `Rejected`), with automatic income entry creation upon delivery.
8. **Income Tracker Module** – Daily income, monthly income, total earnings, business expenses, estimated profit, history table, and HTML5 Canvas Bar & Donut charts.
9. **Tamil Learning Centre** – Bilingual Tamil & English lessons across Tailoring, Cooking, Handicrafts, Digital Marketing, Business Management, and Skill Development with completion tracking.
10. **Trust & Skill Verification** – Upload work samples and certificates; **Verified Skill Badges are displayed only after actual Administrator approval**.
11. **Personalized Skill Growth** – Maps existing skills to complementary higher-value skills, 3-step learning paths, and matched learning centre tutorials.
12. **Women Group Collaboration** – Create/join women collectives, inspect member skills, and post bulk order / procurement opportunities.
13. **Smart Pricing Calculator** – Transparent rule-based calculator (Materials + Labour + Overheads + Profit Margin %) with Tamil Nadu market reference comparisons.
14. **Future Business Growth** – Analyses past DB orders, highlights top products, Tamil Nadu festival/seasonal opportunities, and tracks monthly revenue/order goals.
15. **Customer Feedback & Rating** – Interactive 5-star rating form, review & improvement suggestions, and seller quality rating breakdown.
16. **Government, NGO & Private Support** – Verified Central & Tamil Nadu schemes (MUDRA, TNSRLM Mahalir Thittam, NEEDS, PM Vishwakarma, KMUT, Hand in Hand, RUDSETI) with official links and clear non-guarantee notice.
17. **Job Opportunities** – Verified Government & Private listings across Tamil Nadu with qualification, location, deadline, and official apply portals.
18. **Bilingual Language Selector (English & தமிழ்)** – Central dictionary in `translations.py` translating all UI labels, navigation, forms, statuses, errors, and notifications across all pages while preserving user-entered names and product descriptions.
19. **Three Role-Based Dashboards** – Women Entrepreneur, Customer, and Administrator dashboards.

---

## Database Structure (`skill_to_income.db`)

- `users`: accounts, hashed passwords, roles (`entrepreneur`, `customer`, `admin`), district, locality, skills, verification status
- `products`: seller products, category, price, unit, image path
- `orders`: customer orders, quantity, total amount, delivery address, status
- `income_entries`: entrepreneur daily/monthly income and expense ledger
- `verifications`: uploaded work samples, certificates, admin review status & remarks
- `learning_resources` & `learning_progress`: bilingual courses and completion state
- `groups`, `group_members`, `group_activities`: women collectives and bulk order feed
- `feedback`: 1–5 star ratings, customer reviews, and improvement suggestions
- `support_schemes`, `jobs`, `business_goals`, `inquiries`, `activity_logs`

---

## Sample Demonstration Accounts

| Role | Email / Login | Password |
| :--- | :--- | :--- |
| **Women Entrepreneur (Verified)** | `kavitha@skilltoincome.in` | `Pass@123` |
| **Women Entrepreneur (Pending)** | `anitha@skilltoincome.in` | `Pass@123` |
| **Customer** | `customer@skilltoincome.in` | `Pass@123` |
| **Administrator** | `admin@skilltoincome.in` | `Admin@123` |

---

## Setup & Installation Instructions

```bash
# 1. Navigate to the project folder
cd skill-to-income

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the Flask server (database seeds automatically on first launch)
python app.py
```

Open your browser at **http://127.0.0.1:5000**
