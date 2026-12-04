import os
import sqlite3
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash
from config import Config


def get_db():
    conn = sqlite3.connect(Config.DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def ensure_directories():
    for folder in [
        Config.UPLOAD_FOLDER,
        Config.PROFILE_UPLOAD_FOLDER,
        Config.PRODUCT_UPLOAD_FOLDER,
        Config.VERIFICATION_UPLOAD_FOLDER,
        os.path.join(os.path.dirname(Config.UPLOAD_FOLDER), "images"),
    ]:
        os.makedirs(folder, exist_ok=True)


def init_db():
    ensure_directories()
    conn = get_db()
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            mobile TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('entrepreneur', 'customer', 'admin')),
            district TEXT NOT NULL DEFAULT 'Madurai',
            locality TEXT NOT NULL DEFAULT '',
            skills TEXT DEFAULT '',
            experience_years INTEGER DEFAULT 0,
            bio TEXT DEFAULT '',
            profile_photo TEXT DEFAULT '',
            verification_status TEXT NOT NULL DEFAULT 'Not Submitted' CHECK(verification_status IN ('Not Submitted', 'Pending', 'Approved', 'Rejected')),
            is_active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            seller_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            description TEXT NOT NULL,
            category TEXT NOT NULL,
            price REAL NOT NULL,
            unit TEXT NOT NULL DEFAULT 'per item',
            image_path TEXT DEFAULT '',
            is_available INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL,
            FOREIGN KEY (seller_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL,
            customer_id INTEGER NOT NULL,
            seller_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL DEFAULT 1,
            total_amount REAL NOT NULL,
            delivery_address TEXT NOT NULL,
            notes TEXT DEFAULT '',
            status TEXT NOT NULL DEFAULT 'Pending' CHECK(status IN ('Pending', 'Accepted', 'Preparing', 'Delivered', 'Rejected')),
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE,
            FOREIGN KEY (customer_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (seller_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS income_entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            entry_type TEXT NOT NULL CHECK(entry_type IN ('income', 'expense')),
            title TEXT NOT NULL,
            category TEXT NOT NULL,
            amount REAL NOT NULL,
            entry_date TEXT NOT NULL,
            notes TEXT DEFAULT '',
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS verifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            skill_name TEXT NOT NULL,
            work_sample_desc TEXT NOT NULL,
            work_sample_file TEXT DEFAULT '',
            certificate_file TEXT DEFAULT '',
            status TEXT NOT NULL DEFAULT 'Pending' CHECK(status IN ('Pending', 'Approved', 'Rejected')),
            admin_remarks TEXT DEFAULT '',
            submitted_at TEXT NOT NULL,
            reviewed_at TEXT DEFAULT '',
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS learning_resources (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title_en TEXT NOT NULL,
            title_ta TEXT NOT NULL,
            category TEXT NOT NULL,
            language_tag TEXT NOT NULL DEFAULT 'Bilingual',
            duration TEXT NOT NULL DEFAULT '20 mins',
            level TEXT NOT NULL DEFAULT 'Beginner',
            summary_en TEXT NOT NULL,
            summary_ta TEXT NOT NULL,
            steps_en TEXT NOT NULL,
            steps_ta TEXT NOT NULL,
            video_url TEXT DEFAULT '',
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS learning_progress (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            resource_id INTEGER NOT NULL,
            completed_at TEXT NOT NULL,
            UNIQUE(user_id, resource_id),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (resource_id) REFERENCES learning_resources(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS groups (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            district TEXT NOT NULL,
            focus_skills TEXT NOT NULL,
            description TEXT NOT NULL,
            created_by INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS group_members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            role_in_group TEXT NOT NULL DEFAULT 'Member',
            joined_at TEXT NOT NULL,
            UNIQUE(group_id, user_id),
            FOREIGN KEY (group_id) REFERENCES groups(id) ON DELETE CASCADE,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS group_activities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            activity_type TEXT NOT NULL DEFAULT 'Opportunity',
            title TEXT NOT NULL,
            details TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (group_id) REFERENCES groups(id) ON DELETE CASCADE,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL,
            seller_id INTEGER NOT NULL,
            customer_id INTEGER NOT NULL,
            rating INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
            review_text TEXT NOT NULL,
            suggestion_text TEXT DEFAULT '',
            created_at TEXT NOT NULL,
            FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE,
            FOREIGN KEY (seller_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (customer_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS support_schemes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name_en TEXT NOT NULL,
            name_ta TEXT NOT NULL,
            provider_type TEXT NOT NULL,
            benefit_en TEXT NOT NULL,
            benefit_ta TEXT NOT NULL,
            eligibility_en TEXT NOT NULL,
            eligibility_ta TEXT NOT NULL,
            official_url TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            organization TEXT NOT NULL,
            job_type TEXT NOT NULL,
            qualification TEXT NOT NULL,
            location TEXT NOT NULL,
            salary TEXT NOT NULL,
            deadline TEXT NOT NULL,
            apply_url TEXT NOT NULL,
            description TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS business_goals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL UNIQUE,
            month_label TEXT NOT NULL,
            target_revenue REAL NOT NULL DEFAULT 15000,
            target_orders INTEGER NOT NULL DEFAULT 25,
            updated_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS inquiries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sender_id INTEGER NOT NULL,
            entrepreneur_id INTEGER NOT NULL,
            subject TEXT NOT NULL,
            message TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'New',
            created_at TEXT NOT NULL,
            FOREIGN KEY (sender_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (entrepreneur_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS activity_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            action_type TEXT NOT NULL,
            description TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        """
    )

    conn.commit()
    seed_data(conn)
    conn.close()


def _days_ago(n):
    return (datetime.now() - timedelta(days=n)).strftime("%Y-%m-%d")


def _ts_days_ago(n):
    return (datetime.now() - timedelta(days=n)).strftime("%Y-%m-%d %H:%M:%S")


def seed_data(conn):
    cur = conn.cursor()
    count = cur.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    if count > 0:
        return

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # 1. Seed Users (Entrepreneurs, Customers, Admin)
    users = [
        # (full_name, email, mobile, pw, role, district, locality, skills, exp, bio, photo, ver_status)
        (
            "Kavitha Murugan",
            "kavitha@skilltoincome.in",
            "9876543210",
            "Pass@123",
            "entrepreneur",
            "Madurai",
            "Thirumangalam",
            "Tailoring & Blouse Stitching, Aari & Hand Embroidery",
            6,
            "Specializing in custom bridal Aari embroidery blouses, chudithars, and eco-friendly cotton tote bags for families across Madurai.",
            "/static/images/avatar_kavitha.svg",
            "Approved",
        ),
        (
            "Meenakshi Sundaram",
            "meenakshi@skilltoincome.in",
            "9876543211",
            "Pass@123",
            "entrepreneur",
            "Thanjavur",
            "Pattukkottai",
            "Traditional Cooking & Pickles, Millet Bakery & Snacks",
            8,
            "Making preservative-free homemade mango thokku, gongura pickle, and roasted ragi laddus using traditional cold-pressed gingelly oil.",
            "/static/images/avatar_meenakshi.svg",
            "Approved",
        ),
        (
            "Selvi Annadurai",
            "selvi@skilltoincome.in",
            "9876543212",
            "Pass@123",
            "entrepreneur",
            "Thoothukudi",
            "Udangudi",
            "Palm Leaf & Bamboo Craft, Handmade Jewellery",
            10,
            "Master artisan crafting traditional colourful palm-leaf baskets, wedding thamboolam trays, and eco-friendly gift boxes.",
            "/static/images/avatar_selvi.svg",
            "Approved",
        ),
        (
            "Anitha Rajendran",
            "anitha@skilltoincome.in",
            "9876543213",
            "Pass@123",
            "entrepreneur",
            "Coimbatore",
            "Pollachi",
            "Herbal Soap & Candle Making, Digital Marketing & Packaging",
            4,
            "Producing cold-process neem, turmeric, and hibiscus herbal bath soaps and natural beeswax candles from Pollachi botanicals.",
            "/static/images/avatar_anitha.svg",
            "Pending",
        ),
        (
            "Lakshmi Narayanan",
            "lakshmi@skilltoincome.in",
            "9876543214",
            "Pass@123",
            "entrepreneur",
            "Tiruchirappalli",
            "Srirangam",
            "Terracotta & Pottery, Handmade Jewellery",
            7,
            "Crafting hand-painted terracotta jewellery sets, festive diyas, and indoor clay planters for festivals and weddings.",
            "/static/images/avatar_lakshmi.svg",
            "Approved",
        ),
        (
            "Devi Subramanian",
            "devi@skilltoincome.in",
            "9876543215",
            "Pass@123",
            "entrepreneur",
            "Salem",
            "Attur",
            "Mehndi & Bridal Makeup, Tailoring & Blouse Stitching",
            5,
            "Organic homemade henna cones and bridal mehndi artistry along with alterations and saree fall-pico services.",
            "/static/images/avatar_devi.svg",
            "Not Submitted",
        ),
        (
            "Priya Venkataraman",
            "customer@skilltoincome.in",
            "9840011223",
            "Pass@123",
            "customer",
            "Chennai",
            "Adyar",
            "",
            0,
            "Supporting rural Tamil Nadu women artisans by ordering handmade crafts and healthy millet snacks.",
            "/static/images/avatar_customer.svg",
            "Not Submitted",
        ),
        (
            "Arun Kumar",
            "arun.customer@skilltoincome.in",
            "9840011224",
            "Pass@123",
            "customer",
            "Coimbatore",
            "RS Puram",
            "",
            0,
            "Looking for corporate gift hampers and traditional homemade snacks.",
            "/static/images/avatar_customer.svg",
            "Not Submitted",
        ),
        (
            "Platform Administrator",
            "admin@skilltoincome.in",
            "9000011111",
            "Admin@123",
            "admin",
            "Chennai",
            "Guindy",
            "Platform Verification & Support",
            5,
            "Skill-to-Income platform administrator overseeing skill verification, safety, and learning resources.",
            "/static/images/avatar_admin.svg",
            "Approved",
        ),
    ]

    for u in users:
        cur.execute(
            """
            INSERT INTO users (full_name, email, mobile, password_hash, role, district, locality,
                               skills, experience_years, bio, profile_photo, verification_status, is_active, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?)
            """,
            (
                u[0], u[1], u[2], generate_password_hash(u[3]), u[4], u[5], u[6],
                u[7], u[8], u[9], u[10], u[11], _ts_days_ago(30)
            ),
        )

    # 2. Seed Products
    products = [
        (1, "Handcrafted Aari Bridal Silk Blouse", "Custom hand-embroidered silk cotton blouse with traditional peacock and zari threadwork. Tailored to exact measurements.", "Tailoring & Embroidery", 1450.0, "per blouse", "/static/images/prod_aari.svg"),
        (1, "Quilted Cotton Shopping Tote Bag (Set of 2)", "Washable, sturdy hand-stitched cotton tote bags with inner pocket for daily grocery and office use.", "Tailoring & Embroidery", 420.0, "set of 2", "/static/images/prod_tote.svg"),
        (2, "Traditional Madurai Mango Avakkai Pickle (500g)", "Sun-dried farm mangoes blended with cold-pressed sesame oil and stone-ground spices. Zero preservatives.", "Homemade Food & Pickles", 280.0, "500g jar", "/static/images/prod_pickle.svg"),
        (2, "Ragi & Karupatti Millet Laddu Box (12 pcs)", "Nutritious finger millet balls sweetened with organic palm jaggery, ghee, and roasted cashews.", "Millet & Traditional Snacks", 340.0, "box of 12", "/static/images/prod_laddu.svg"),
        (3, "Udangudi Woven Palm-Leaf Thamboolam Basket", "Colourful handwoven palmyra leaf gift basket ideal for weddings, poojas, and festive return gifts.", "Palm Leaf & Basket Weaving", 260.0, "per basket", "/static/images/prod_basket.svg"),
        (3, "Eco-Friendly Palm Leaf Storage Box Set", "Set of 3 nested artisan storage boxes crafted by Udangudi women self-help artisans.", "Palm Leaf & Basket Weaving", 690.0, "set of 3", "/static/images/prod_box.svg"),
        (4, "Pollachi Neem & Kasturi Turmeric Herbal Soap (Pack of 3)", "100% handmade cold-process botanical bathing bars enriched with coconut oil and natural turmeric.", "Organic Soaps & Cosmetics", 315.0, "pack of 3", "/static/images/prod_soap.svg"),
        (5, "Srirangam Hand-Painted Terracotta Necklace Set", "Lightweight baked clay choker necklace and matching jhumka earrings painted with eco-safe acrylics.", "Jewellery & Accessories", 480.0, "per set", "/static/images/prod_terracotta.svg"),
        (5, "Festive Lotus Clay Diya Gift Pack (8 pcs)", "Hand-moulded and brightly painted terracotta lamps ready for Karthigai Deepam and Diwali.", "Handicrafts & Pottery", 240.0, "pack of 8", "/static/images/prod_diya.svg"),
        (6, "Fresh Organic Rajasthani Henna Cones (Pack of 5)", "Hand-rolled preservative-free bridal mehndi cones infused with pure eucalyptus and clove essential oils.", "Beauty & Mehndi Services", 175.0, "pack of 5", "/static/images/prod_mehndi.svg"),
    ]

    for p in products:
        cur.execute(
            """
            INSERT INTO products (seller_id, name, description, category, price, unit, image_path, is_available, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?)
            """,
            (p[0], p[1], p[2], p[3], p[4], p[5], p[6], _ts_days_ago(20)),
        )

    # 3. Seed Orders
    orders = [
        (1, 7, 1, 1, 1450.0, "14 Gandhi Nagar, Adyar, Chennai - 600020", "Size 36, maroon sleeve piping preferred", "Delivered", 14),
        (3, 7, 2, 2, 560.0, "14 Gandhi Nagar, Adyar, Chennai - 600020", "Pack securely for travel", "Delivered", 10),
        (5, 8, 3, 10, 2600.0, "22 DB Road, RS Puram, Coimbatore - 641002", "Wedding bulk return gift order", "Preparing", 4),
        (4, 7, 2, 3, 1020.0, "14 Gandhi Nagar, Adyar, Chennai - 600020", "Less sweet if possible", "Accepted", 2),
        (8, 8, 5, 2, 960.0, "22 DB Road, RS Puram, Coimbatore - 641002", "Gift wrap requested", "Pending", 1),
        (2, 7, 1, 2, 840.0, "14 Gandhi Nagar, Adyar, Chennai - 600020", "Bright floral print preferred", "Delivered", 6),
        (7, 8, 4, 4, 1260.0, "22 DB Road, RS Puram, Coimbatore - 641002", "Corporate Diwali hamper sample", "Pending", 0),
    ]

    for o in orders:
        cur.execute(
            """
            INSERT INTO orders (product_id, customer_id, seller_id, quantity, total_amount, delivery_address, notes, status, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (o[0], o[1], o[2], o[3], o[4], o[5], o[6], o[7], _ts_days_ago(o[8]), _ts_days_ago(max(0, o[8] - 1))),
        )

    # 4. Seed Income & Expense Entries
    income_entries = [
        (1, "income", "Bridal Aari Blouse Order #1", "Tailoring Sales", 1450.0, _days_ago(14), "Completed order for Chennai customer"),
        (1, "income", "Cotton Tote Bags Order #6", "Tailoring Sales", 840.0, _days_ago(6), "2 sets delivered"),
        (1, "income", "Local Saree Blouse Stitching (4 pcs)", "Direct Stitching", 1800.0, _days_ago(2), "Walk-in Madurai neighbourhood orders"),
        (1, "income", "Chudithar & Alteration Work", "Direct Stitching", 650.0, _days_ago(0), "Today's boutique earnings"),
        (1, "expense", "Zari Thread, Beads & Lining Fabric", "Raw Materials", 920.0, _days_ago(12), "Purchased from Madurai Vilakkuthoon market"),
        (1, "expense", "Sewing Machine Servicing & Needles", "Equipment", 350.0, _days_ago(5), "Monthly maintenance"),
        (2, "income", "Mango Avakkai Pickle Batch", "Food Sales", 1680.0, _days_ago(10), "6 jars sold"),
        (2, "income", "Ragi Millet Laddu Festival Pack", "Snacks Sales", 2040.0, _days_ago(3), "Local + online orders"),
        (2, "expense", "Cold-Pressed Gingelly Oil & Jaggery", "Ingredients", 1100.0, _days_ago(11), "Organic farm procurement"),
        (3, "income", "Wedding Palm-Leaf Basket Batch", "Handicraft Sales", 3200.0, _days_ago(7), "Bulk SHG craft order"),
        (3, "expense", "Natural Dyes & Palmyra Strips", "Raw Materials", 850.0, _days_ago(9), "Udangudi market supply"),
    ]
    for e in income_entries:
        cur.execute(
            """
            INSERT INTO income_entries (user_id, entry_type, title, category, amount, entry_date, notes, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (e[0], e[1], e[2], e[3], e[4], e[5], e[6], now),
        )

    # 5. Seed Verifications
    verifications = [
        (1, "Aari & Hand Embroidery", "Submitted 3 bridal blouse sleeve embroidery photos and district tailoring training certificate.", "/static/images/prod_aari.svg", "/static/images/cert_sample.svg", "Approved", "Verified authentic handwork and TN Skill Development certificate.", _ts_days_ago(25), _ts_days_ago(23)),
        (2, "Traditional Cooking & Pickles", "FSSAI Basic Hygiene registration copy and homemade pickle packaging photos.", "/static/images/prod_pickle.svg", "/static/images/cert_sample.svg", "Approved", "Hygiene standards and food preparation photos verified.", _ts_days_ago(22), _ts_days_ago(20)),
        (3, "Palm Leaf & Bamboo Craft", "Artisan ID card from Handicrafts Board and woven basket samples.", "/static/images/prod_basket.svg", "/static/images/cert_sample.svg", "Approved", "Verified master craftsperson credentials.", _ts_days_ago(20), _ts_days_ago(18)),
        (4, "Herbal Soap & Candle Making", "Batch photos of cold-process neem soaps and herbal formulation workshop certificate.", "/static/images/prod_soap.svg", "/static/images/cert_sample.svg", "Pending", "", _ts_days_ago(2), ""),
        (5, "Terracotta & Pottery", "Kiln-fired terracotta jewellery samples and Mahalir Thittam craft training certificate.", "/static/images/prod_terracotta.svg", "/static/images/cert_sample.svg", "Approved", "Approved for Jewellery & Handicrafts category.", _ts_days_ago(18), _ts_days_ago(16)),
    ]
    for v in verifications:
        cur.execute(
            """
            INSERT INTO verifications (user_id, skill_name, work_sample_desc, work_sample_file, certificate_file, status, admin_remarks, submitted_at, reviewed_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            v,
        )

    # 6. Seed Tamil Learning Centre Resources
    lessons = [
        (
            "Bridal Aari Embroidery & Zari Finishing",
            "மணப்பெண் ஆரி எம்பிராய்டரி மற்றும் ஜரி வேலைப்பாடு",
            "Tailoring",
            "Tamil & English",
            "25 mins",
            "Intermediate",
            "Learn frame tensioning, chain stitch mastery, bead loading, and neat blouse neckline finishing for high-value bridal orders.",
            "மணப்பெண் பிளவுஸ் ஆர்டர்களுக்கு பிரேம் அமைத்தல், செயின் தையல், மணி கோர்த்தல் மற்றும் நேர்த்தியான கழுத்து வடிவமைப்பு நுணுக்கங்களைக் கற்றுக்கொள்ளுங்கள்.",
            "1. Fix silk fabric tightly on the wooden Aari cot.|2. Mark floral motifs with carbon tracing paper.|3. Practice uniform chain stitches using Tulips #14 needle.|4. Secure zari knots cleanly on the reverse side.",
            "1. மர ஆரி கட்டிலில் பட்டுத் துணியை இறுக்கமாகப் பொருத்தவும்.|2. கார்பன் தாள் கொண்டு பூ வடிவங்களை வரையவும்.|3. #14 ஊசி மூலம் சீரான செயின் தையல் பயிற்சி செய்யவும்.|4. பின்புறத்தில் ஜரி முடிச்சுகளை உறுதியாகப் போடவும்.",
            "https://www.youtube.com/results?search_query=aari+embroidery+tutorial+tamil",
        ),
        (
            "Hygienic Pickle & Millet Snack Packaging",
            "சுகாதாரமான ஊறுகாய் & சிறுதானிய தின்பண்ட பேக்கேஜிங்",
            "Cooking",
            "Tamil",
            "20 mins",
            "Beginner",
            "Step-by-step guide to sterilizing glass jars, moisture-proof sealing, FSSAI basic labelling, and increasing shelf life naturally.",
            "கண்ணாடி பாட்டில்களை கிருமி நீக்கம் செய்தல், ஈரப்பதம் இல்லாமல் பேக் செய்தல், FSSAI லேபிள் மற்றும் இயற்கை முறையில் நீண்ட நாள் கெடாமல் பாதுகாத்தல்.",
            "1. Wash and sun-dry glass jars thoroughly.|2. Use roasted sesame oil layer on top for natural preservation.|3. Print batch date, ingredients, and net weight clearly.|4. Seal with heat-shrink neck bands.",
            "1. கண்ணாடி பாட்டில்களை கழுவி வெயிலில் நன்கு உலர்த்தவும்.|2. இயற்கை பாதுகாப்பிற்கு மேலே நல்லெண்ணெய் படலம் சேர்க்கவும்.|3. தயாரிப்பு தேதி, பொருட்கள் மற்றும் எடையை அச்சிடவும்.|4. ஹீட்-சீல் மூடி கொண்டு பாதுகாப்பாக மூடவும்.",
            "https://www.youtube.com/results?search_query=homemade+pickle+business+packaging+tamil",
        ),
        (
            "Natural Dyeing for Palm Leaf & Eco Baskets",
            "பனை ஓலை கூடைகளுக்கு இயற்கை சாயம் ஏற்றுதல்",
            "Handicraft",
            "Tamil & English",
            "30 mins",
            "Intermediate",
            "Create vibrant, eco-safe colours using turmeric, sappanwood, and indigo leaves to double the retail value of woven baskets.",
            "மஞ்சள், பதிமுகம் மற்றும் அவுரி இலைகள் கொண்டு பனை ஓலைகளுக்கு பாதுகாப்பான இயற்கை வண்ணம் ஏற்றி கூடைகளின் மதிப்பை இரட்டிப்பாக்குதல்.",
            "1. Split and boil young palmyra strips for 15 minutes.|2. Prepare natural dye bath with alum mordant.|3. Simmer strips evenly and shade-dry to retain brightness.|4. Weave uniform edges for export-grade finish.",
            "1. இளம் பனை ஓலை நார்களை 15 நிமிடம் கொதிக்க வைக்கவும்.|2. படிகாரத்துடன் இயற்கை சாயக் கரைசல் தயாரிக்கவும்.|3. ஓலைகளை சாயத்தில் ஊறவைத்து நிழலில் உலர்த்தவும்.|4. ஓரங்களை சீராகப் பின்னி அழகிய வடிவம் கொடுக்கவும்.",
            "https://www.youtube.com/results?search_query=palm+leaf+basket+weaving+tamil",
        ),
        (
            "WhatsApp Business & Smartphone Product Photography",
            "வாட்ஸ்அப் பிசினஸ் & மொபைல் புகைப்படக் கலை",
            "Digital Marketing",
            "Tamil & English",
            "18 mins",
            "Beginner",
            "Take bright daylight photos with your phone, create a WhatsApp Catalog, and share payment UPI links safely with customers.",
            "ஸ்மார்ட்போன் மூலம் பகல் வெளிச்சத்தில் தெளிவான தயாரிப்பு புகைப்படம் எடுத்தல், வாட்ஸ்அப் கேட்டலாக் உருவாக்கல் மற்றும் UPI கட்டணம் பெறுதல்.",
            "1. Shoot near a bright window using a clean white or pastel cloth background.|2. Create a WhatsApp Business Catalogue with clear prices.|3. Add district delivery timelines in your description.|4. Share customer review screenshots to build trust.",
            "1. ஜன்னல் அருகே வெளிச்சத்தில் வெள்ளை அல்லது மெல்லிய நிறத் துணி பின்னணியில் புகைப்படம் எடுக்கவும்.|2. விலை விவரங்களுடன் வாட்ஸ்அப் கேட்டலாக் அமைக்கவும்.|3. டெலிவரி நாட்களைத் தெளிவாகக் குறிப்பிடவும்.|4. வாடிக்கையாளர் கருத்துகளைப் பகிர்ந்து நம்பிக்கையை வளர்க்கவும்.",
            "https://www.youtube.com/results?search_query=whatsapp+business+catalog+tutorial+tamil",
        ),
        (
            "Simple Bookkeeping, Costing & Profit Planning",
            "எளிய கணக்கு பராமரிப்பு & லாபத் திட்டமிடல்",
            "Business Management",
            "Tamil & English",
            "22 mins",
            "Beginner",
            "Separate household money from business cash, calculate hidden electricity/transport costs, and set monthly savings targets.",
            "குடும்பச் செலவையும் தொழில் வரவு-செலவையும் தனித்தனியாகப் பிரித்து, மறைமுகச் செலவுகளைக் கணக்கிட்டு மாத சேமிப்பு இலக்கு நிர்ணயித்தல்.",
            "1. Maintain a separate notebook or Skill-to-Income Income Tracker for business cash.|2. Include packaging, thread, gas, and travel in unit cost.|3. Pay yourself a fixed wage before counting net profit.|4. Reinvest 20% of monthly profit into raw materials.",
            "1. தொழிலுக்கென தனி வரவு-செலவு நோட்டு அல்லது Income Tracker பயன்படுத்தவும்.|2. பேக்கேஜிங், எரிவாயு மற்றும் பயணச் செலவுகளையும் அடக்க விலையில் சேர்க்கவும்.|3. நிகர லாபத்திற்கு முன் உங்கள் உழைப்புக் கூலியைக் கணக்கிடவும்.|4. மாத லாபத்தில் 20% மூலப்பொருட்களில் மறுமுதலீடு செய்யவும்.",
            "https://www.youtube.com/results?search_query=small+business+bookkeeping+tamil",
        ),
        (
            "Cold-Process Herbal Soap & Safe Formulation",
            "மூலிகை சோப்பு தயாரிப்பு & பாதுகாப்பான முறைகள்",
            "Skill Development",
            "English & Tamil",
            "28 mins",
            "Advanced",
            "Measure oil-to-lye ratios accurately, cure herbal soaps for 4 weeks, and market natural skincare packs for gift hampers.",
            "எண்ணெய் மற்றும் மூலிகை அளவுகளைத் துல்லியமாகக் கணக்கிட்டு, 4 வாரம் உலர்த்தி தரமான இயற்கை சோப்புகளை பரிசுத் தொகுப்பாக விற்பனை செய்தல்.",
            "1. Wear gloves and goggles when mixing lye solution in a ventilated area.|2. Blend coconut, castor, and neem oils at 40°C.|3. Pour into silicone moulds and cure for 28 days.|4. Test pH strips before packaging.",
            "1. காற்றோட்டமான இடத்தில் கையுறை, கண்ணாடி அணிந்து கரைசலைக் கலக்கவும்.|2. தேங்காய், விளக்கெண்ணெய் மற்றும் வேப்பெண்ணெய் 40°C-இல் கலக்கவும்.|3. சிலிகான் அச்சில் ஊற்றி 28 நாட்கள் உலர்த்தவும்.|4. பேக்கிங் முன் pH அளவைச் சோதிக்கவும்.",
            "https://www.youtube.com/results?search_query=herbal+soap+making+tamil",
        ),
    ]
    for l in lessons:
        cur.execute(
            """
            INSERT INTO learning_resources (title_en, title_ta, category, language_tag, duration, level, summary_en, summary_ta, steps_en, steps_ta, video_url, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (*l, now),
        )

    # 7. Seed Women Entrepreneur Groups & Activities
    groups = [
        ("Madurai Malligai Tailors & Designers Collective", "Madurai", "Tailoring, Aari Embroidery, Boutique Packaging", "A collaborative group of 18 rural & semi-urban tailors sharing bulk school uniform orders and bridal boutique leads.", 1),
        ("Cauvery Delta Millet & Homemade Foods SHG", "Thanjavur", "Millet Snacks, Pickles, Masala Powders", "Women food entrepreneurs across Thanjavur and Trichy pooling bulk grain purchases and festive sweet box orders.", 2),
        ("Southern Palm & Terracotta Artisans Network", "Thoothukudi", "Palm Leaf Craft, Terracotta Jewellery, Eco Hampers", "Connecting craftswomen in Thoothukudi and Tiruchirappalli to fulfil corporate & wedding eco-gift hampers together.", 3),
    ]
    for g in groups:
        cur.execute(
            """
            INSERT INTO groups (name, district, focus_skills, description, created_by, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (*g, _ts_days_ago(15)),
        )

    memberships = [
        (1, 1, "Group Lead"),
        (1, 6, "Member"),
        (2, 2, "Group Lead"),
        (2, 4, "Member"),
        (3, 3, "Group Lead"),
        (3, 5, "Member"),
    ]
    for m in memberships:
        cur.execute(
            "INSERT INTO group_members (group_id, user_id, role_in_group, joined_at) VALUES (?, ?, ?, ?)",
            (m[0], m[1], m[2], _ts_days_ago(12)),
        )

    group_acts = [
        (1, 1, "Bulk Order", "250 Cotton School Bags Order - Madurai Trust", "Received inquiry for 250 stitched cotton bags needed by next month. Looking for 3 fellow tailors to split 60 bags each."),
        (2, 2, "Opportunity", "Wholesale Millet Procurement from Organic Farm", "Buying 100 kg Ragi & Thinai directly from Pudukkottai farmer collective to reduce raw cost by 18%."),
        (3, 3, "Bulk Order", "500 Eco Wedding Thamboolam Baskets + Clay Diyas", "Combining Udangudi palm baskets with Srirangam clay diyas for a Chennai wedding hamper order."),
    ]
    for a in group_acts:
        cur.execute(
            "INSERT INTO group_activities (group_id, user_id, activity_type, title, details, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (*a, _ts_days_ago(3)),
        )

    # 8. Seed Feedback & Ratings
    feedback_list = [
        (1, 1, 7, 5, "Exquisite Aari embroidery work! Fit was spot on and delivered right on time to Chennai.", "Adding blouse measurement chart photo on the product page will help more buyers."),
        (3, 2, 7, 5, "Authentic Madurai taste, reminds me of grandmother's homemade avakkai. Zero oil leakage!", "Offer a 250g trial jar size too."),
        (2, 1, 7, 4, "Very sturdy cotton tote bags, great stitching quality.", "Would love more pastel colour options."),
        (5, 3, 8, 5, "Colourful and eco-friendly baskets — all wedding guests appreciated them.", "Keep bulk discount tiers visible."),
    ]
    for f in feedback_list:
        cur.execute(
            "INSERT INTO feedback (product_id, seller_id, customer_id, rating, review_text, suggestion_text, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (*f, _ts_days_ago(5)),
        )

    # 9. Seed Government, SHG, NGO & Private Support Schemes
    schemes = [
        (
            "Pradhan Mantri MUDRA Yojana (PMMY)",
            "பிரதம மந்திரி முத்ரா திட்டம் (PMMY)",
            "Central Govt",
            "Collateral-free micro-business loans up to ₹10 Lakh (Shishu, Kishor, Tarun categories) for women micro-enterprises.",
            "பெண்கள் சிறு தொழில் தொடங்க ₹10 லட்சம் வரை பிணையில்லாத கடன் உதவி (சிசு, கிஷோர், தருண் பிரிவுகள்).",
            "Indian women entrepreneurs engaged in manufacturing, tailoring, food processing, trading, or services.",
            "தையல், உணவுத் தயாரிப்பு, கைவினை அல்லது சேவைத் தொழில் செய்யும் இந்தியப் பெண்கள்.",
            "https://www.mudra.org.in/",
        ),
        (
            "Tamil Nadu Mahalir Thittam (TNSRLM)",
            "தமிழ்நாடு மகளிர் திட்டம் (TNSRLM)",
            "Tamil Nadu Govt",
            "Strengthens Women Self-Help Groups (SHGs) with revolving funds, skill training, bank credit linkage, and marketing fairs.",
            "மகளிர் சுயஉதவிக் குழுக்களுக்கு சுழல் நிதி, திறன் பயிற்சி, வங்கிக் கடன் இணைப்பு மற்றும் விற்பனைக் கண்காட்சி வாய்ப்புகள்.",
            "Women residing in rural and urban Tamil Nadu forming or joining registered SHGs.",
            "தமிழ்நாட்டில் உள்ள கிராமப்புற மற்றும் நகர்ப்புற மகளிர் சுயஉதவிக் குழு உறுப்பினர்கள்.",
            "https://www.tnsrlm.tn.gov.in/",
        ),
        (
            "NEEDS (New Entrepreneur-cum-Enterprise Development Scheme)",
            "புதிய தொழில் முனைவோர் மற்றும் தொழில் மேம்பாட்டுத் திட்டம் (NEEDS)",
            "Tamil Nadu Govt",
            "25% capital subsidy (up to ₹75 Lakh) plus 3% interest subvention for first-generation entrepreneurs in Tamil Nadu.",
            "தமிழ்நாட்டின் முதல் தலைமுறை தொழில் முனைவோருக்கு 25% மூலதன மானியம் மற்றும் 3% வட்டி தள்ளுபடி.",
            "Educated youth and women aged 21–45 (upper age limit relaxed for women) with viable project plans.",
            "21–45 வயதுக்குட்பட்ட (பெண்களுக்கு வயது வரம்பு தளர்வு உண்டு) தகுதியான தொழில் திட்டமுடையோர்.",
            "https://www.msmeonline.tn.gov.in/needs/",
        ),
        (
            "PM Vishwakarma Scheme",
            "பிஎம் விஸ்வகர்மா திட்டம்",
            "Central Govt",
            "Recognition certificate & ID card, ₹15,000 toolkit e-voucher, skill training stipend, and concessional credit for traditional artisans.",
            "பாரம்பரிய கைவினைஞர்களுக்கு அடையாள அட்டை, ₹15,000 கருவிப் பெட்டகம், பயிற்சி உதவித்தொகை மற்றும் குறைந்த வட்டிக் கடன்.",
            "Traditional craftspeople including tailors (Darzi), basket weavers, potters, garland makers, and artisans.",
            "தையல் கலைஞர்கள், கூடை பின்னுபவர்கள், மட்பாண்டக் கலைஞர்கள் மற்றும் பாரம்பரிய கைவினைஞர்கள்.",
            "https://pmvishwakarma.gov.in/",
        ),
        (
            "Kalaignar Magalir Urimai Thogai & Pudhumai Penn",
            "கலைஞர் மகளிர் உரிமைத் தொகை & புதுமைப் பெண் திட்டம்",
            "Tamil Nadu Govt",
            "Direct monthly financial support of ₹1,000 for eligible women heads of families and ₹1,000/month for girl students in higher education.",
            "தகுதியான குடும்பத் தலைவிகளுக்கு மாதம் ₹1,000 உரிமைத் தொகை மற்றும் உயர்கல்வி பயிலும் மாணவிகளுக்கு மாதம் ₹1,000 உதவி.",
            "Verified eligible Tamil Nadu residents meeting state portal norms.",
            "தமிழக அரசின் தகுதி விதிகளின்படி சரிபார்க்கப்பட்ட பயனாளிகள்.",
            "https://kmut.tn.gov.in/",
        ),
        (
            "Hand in Hand India – Women Entrepreneurship & SHG Support",
            "ஹேண்ட் இன் ஹேண்ட் இந்தியா – மகளிர் சுயதொழில் ஆதரவு",
            "NGO",
            "Free micro-enterprise training, SHG digital literacy, and market linkage workshops across Tamil Nadu districts.",
            "தமிழ்நாடு முழுவதும் மகளிருக்கு இலவச தொழில் பயிற்சி, டிஜிட்டல் எழுத்தறிவு மற்றும் சந்தை இணைப்புப் பட்டறைகள்.",
            "Rural and semi-urban women seeking mentorship and SHG enterprise support.",
            "வழிகாட்டுதல் மற்றும் தொழில் பயிற்சி தேடும் கிராமப்புற/நகர்ப்புற பெண்கள்.",
            "https://www.hihindia.org/",
        ),
        (
            "RUDSETI / RSETI Free Residential Entrepreneurship Training",
            "RUDSETI / RSETI இலவச தொழில் முனைவோர் பயிற்சி",
            "Private",
            "Free skill training in tailoring, food processing, beauty parlour, and agarbatti/candle making with bank credit guidance.",
            "தையல், உணவுப் பதப்படுத்துதல், அழகுக்கலை மற்றும் மெழுகுவர்த்தி தயாரிப்பில் இலவச பயிற்சியுடன் வங்கிக் கடன் வழிகாட்டுதல்.",
            "Unemployed rural women aged 18–45 in Tamil Nadu districts.",
            "தமிழ்நாட்டு மாவட்டங்களில் உள்ள 18–45 வயது கிராமப்புற பெண்கள்.",
            "https://www.rudsetitraining.org/",
        ),
    ]
    for s in schemes:
        cur.execute(
            """
            INSERT INTO support_schemes (name_en, name_ta, provider_type, benefit_en, benefit_ta, eligibility_en, eligibility_ta, official_url, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (*s, now),
        )

    # 10. Seed Verified Job Opportunities
    jobs = [
        ("Community Resource Person / Block Coordinator (TNSRLM)", "Tamil Nadu Corporation for Development of Women (Mahalir Thittam)", "Government", "Any Degree / SHG Experience", "Madurai & District Blocks", "₹15,000 – ₹22,000 / month", "2026-12-30", "https://www.tnsrlm.tn.gov.in/", "Support women self-help groups with livelihood bookkeeping, bank linkage, and training coordination."),
        ("Anganwadi Worker & Helper Recruitment (ICDS)", "Social Welfare & Women Empowerment Dept, Govt of Tamil Nadu", "Government", "10th / 12th Pass (Local Resident)", "Coimbatore, Salem, Tirunelveli", "Govt Pay Scale (₹10,000 – ₹18,000)", "2027-01-15", "https://icds.tn.nic.in/", "Early childhood nutrition, preschool care, and maternal health outreach at local village centres."),
        ("Gramin Dak Sevak (GDS) – Tamil Nadu Postal Circle", "India Post (Dept of Posts, Govt of India)", "Government", "10th Pass with Tamil Knowledge", "All 38 Districts, Tamil Nadu", "₹12,000 – ₹29,380 / month", "2027-01-20", "https://indiapostgdsonline.gov.in/", "Branch Postmaster & Dak Sevak roles in rural post offices across Tamil Nadu."),
        ("Apparel Pattern Maker & Quality Checker", "Tiruppur Export Apparel Cluster (Verified Partner)", "Private", "ITI Tailoring / 10th Pass + Stitching Skill", "Tiruppur", "₹14,000 – ₹20,000 / month + Transport", "2026-12-28", "https://www.ncs.gov.in/", "Day-shift garment finishing, quality inspection, and pattern cutting roles with women-friendly transport."),
        ("Precision Assembly & Quality Associate (Women Workforce)", "SIPCOT Electronics Manufacturing Hub", "Private", "12th Pass / Diploma", "Hosur (Krishnagiri) & Sriperumbudur", "₹16,500 – ₹21,000 / month + Hostel", "2027-01-10", "https://www.tnprivatejobs.tn.gov.in/", "Safe dormitory facility, free meals, and structured technical training for women applicants."),
        ("Rural BPO & Tamil Data Support Executive", "DesiCrew / Rural BPO Initiative", "Private", "Any Graduate / Basic Computer Skill", "Kumbakonam (Thanjavur) & Trichy", "₹13,000 – ₹18,000 / month", "2027-01-05", "https://www.tnprivatejobs.tn.gov.in/", "Work from semi-urban rural centres handling Tamil customer support and data digitization."),
    ]
    for j in jobs:
        cur.execute(
            """
            INSERT INTO jobs (title, organization, job_type, qualification, location, salary, deadline, apply_url, description, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (*j, now),
        )

    # 11. Seed Business Goal for Demo Entrepreneur
    cur.execute(
        "INSERT INTO business_goals (user_id, month_label, target_revenue, target_orders, updated_at) VALUES (?, ?, ?, ?, ?)",
        (1, datetime.now().strftime("%B %Y"), 12000.0, 20, now),
    )

    # 12. Seed Platform Activity Logs
    logs = [
        (1, "Verification", "Kavitha Murugan's Aari Embroidery skill verified by Admin"),
        (7, "Order", "Customer Priya Venkataraman ordered Handcrafted Aari Bridal Silk Blouse"),
        (3, "Group", "Selvi Annadurai posted a bulk order opportunity for 500 eco wedding baskets"),
        (4, "Verification", "Anitha Rajendran submitted Herbal Soap certification for Admin review"),
    ]
    for lg in logs:
        cur.execute(
            "INSERT INTO activity_logs (user_id, action_type, description, created_at) VALUES (?, ?, ?, ?)",
            (lg[0], lg[1], lg[2], _ts_days_ago(1)),
        )

    conn.commit()
