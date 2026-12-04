import json
from collections import defaultdict
from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash
from config import Config, DISTRICT_COORDS, PRODUCT_CATEGORIES, SKILL_OPTIONS
from database import get_db
from helpers import (
    translator,
    get_current_user,
    login_required,
    save_uploaded_file,
    mask_phone,
    mask_email,
    log_activity,
)

modules_bp = Blueprint("modules", __name__)


@modules_bp.route("/")
def index():
    conn = get_db()
    women_count = conn.execute("SELECT COUNT(*) FROM users WHERE role = 'entrepreneur' AND is_active = 1").fetchone()[0]
    product_count = conn.execute("SELECT COUNT(*) FROM products WHERE is_available = 1").fetchone()[0]
    order_count = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    district_count = conn.execute("SELECT COUNT(DISTINCT district) FROM users WHERE role = 'entrepreneur'").fetchone()[0]

    featured_women = conn.execute(
        """
        SELECT u.*,
               (SELECT COUNT(*) FROM products p WHERE p.seller_id = u.id AND p.is_available = 1) AS product_count,
               (SELECT COALESCE(AVG(f.rating), 0) FROM feedback f WHERE f.seller_id = u.id) AS avg_rating
        FROM users u
        WHERE u.role = 'entrepreneur' AND u.is_active = 1
        ORDER BY (CASE WHEN u.verification_status = 'Approved' THEN 0 ELSE 1 END), u.id ASC
        LIMIT 6
        """
    ).fetchall()

    popular_products = conn.execute(
        """
        SELECT p.*, u.full_name AS seller_name, u.district AS seller_district,
               u.locality AS seller_locality, u.verification_status AS seller_verified,
               COALESCE((SELECT AVG(f.rating) FROM feedback f WHERE f.product_id = p.id), 0) AS avg_rating,
               COALESCE((SELECT COUNT(*) FROM feedback f WHERE f.product_id = p.id), 0) AS review_count
        FROM products p
        JOIN users u ON p.seller_id = u.id
        WHERE p.is_available = 1 AND u.is_active = 1
        ORDER BY p.id ASC
        LIMIT 6
        """
    ).fetchall()
    conn.close()

    return render_template(
        "index.html",
        stats={
            "women": women_count,
            "products": product_count,
            "orders": order_count,
            "districts": max(district_count, 1),
        },
        featured_women=featured_women,
        popular_products=popular_products,
    )


@modules_bp.route("/about")
def about():
    return render_template("about.html")


@modules_bp.route("/modules")
def modules_directory():
    return render_template("about.html", focus_modules=True)


# 4. WOMEN REGISTRATION MODULE
@modules_bp.route("/modules/women-registration", methods=["GET", "POST"])
def women_registration():
    t = translator()
    user = get_current_user()
    conn = get_db()

    if request.method == "POST":
        if not user:
            conn.close()
            flash(t("msg_auth_required"), "warning")
            return redirect(url_for("auth.login", next=request.path))

        full_name = request.form.get("full_name", "").strip()
        district = request.form.get("district", user["district"]).strip()
        locality = request.form.get("locality", "").strip()
        experience_years = request.form.get("experience_years", "0").strip()
        bio = request.form.get("bio", "").strip()
        selected_skills = request.form.getlist("skills_check")
        other_skill = request.form.get("other_skill", "").strip()
        skills_list = [s.strip() for s in selected_skills if s.strip()]
        if other_skill:
            skills_list.append(other_skill)
        skills_str = ", ".join(skills_list)

        if not full_name or not locality:
            conn.close()
            flash(t("msg_fill_required"), "error")
            return redirect(url_for("modules.women_registration"))

        try:
            exp_val = max(0, int(experience_years or 0))
        except ValueError:
            exp_val = 0

        photo_url = user["profile_photo"]
        if "profile_photo" in request.files:
            uploaded = save_uploaded_file(
                request.files["profile_photo"],
                Config.PROFILE_UPLOAD_FOLDER,
                Config.ALLOWED_IMAGE_EXTENSIONS,
                "/static/uploads/profiles",
            )
            if uploaded:
                photo_url = uploaded

        conn.execute(
            """
            UPDATE users
            SET full_name = ?, district = ?, locality = ?, skills = ?,
                experience_years = ?, bio = ?, profile_photo = ?
            WHERE id = ?
            """,
            (full_name, district, locality, skills_str, exp_val, bio, photo_url, user["id"]),
        )
        conn.commit()
        conn.close()
        log_activity(user["id"], "Profile", f"{full_name} updated entrepreneur profile")
        flash(t("msg_profile_updated"), "success")
        return redirect(url_for("modules.women_registration"))

    entrepreneurs = conn.execute(
        """
        SELECT id, full_name, district, locality, skills, experience_years, bio, profile_photo, verification_status
        FROM users
        WHERE role = 'entrepreneur' AND is_active = 1
        ORDER BY (CASE WHEN verification_status = 'Approved' THEN 0 ELSE 1 END), id DESC
        """
    ).fetchall()
    conn.close()

    user_skills = [s.strip() for s in (user["skills"] or "").split(",") if s.strip()] if user else []
    other_user_skills = [s for s in user_skills if s not in SKILL_OPTIONS]

    return render_template(
        "women_registration.html",
        entrepreneurs=entrepreneurs,
        user_skills=user_skills,
        other_user_skill=", ".join(other_user_skills),
    )


# 5. PRODUCT SHOWCASE MODULE
@modules_bp.route("/products")
@modules_bp.route("/modules/products")
def products():
    q = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    district = request.args.get("district", "").strip()
    verified_only = request.args.get("verified_only") == "1"

    sql = """
        SELECT p.*, u.full_name AS seller_name, u.district AS seller_district,
               u.locality AS seller_locality, u.verification_status AS seller_verified,
               COALESCE((SELECT AVG(f.rating) FROM feedback f WHERE f.product_id = p.id), 0) AS avg_rating,
               COALESCE((SELECT COUNT(*) FROM feedback f WHERE f.product_id = p.id), 0) AS review_count
        FROM products p
        JOIN users u ON p.seller_id = u.id
        WHERE p.is_available = 1 AND u.is_active = 1
    """
    params = []
    if q:
        sql += " AND (LOWER(p.name) LIKE LOWER(?) OR LOWER(p.description) LIKE LOWER(?) OR LOWER(u.full_name) LIKE LOWER(?))"
        like_q = f"%{q}%"
        params.extend([like_q, like_q, like_q])
    if category:
        sql += " AND p.category = ?"
        params.append(category)
    if district:
        sql += " AND u.district = ?"
        params.append(district)
    if verified_only:
        sql += " AND u.verification_status = 'Approved'"

    sql += " ORDER BY p.id DESC"
    conn = get_db()
    rows = conn.execute(sql, params).fetchall()
    conn.close()

    return render_template(
        "products.html",
        products=rows,
        filters={"q": q, "category": category, "district": district, "verified_only": verified_only},
    )


@modules_bp.route("/products/add", methods=["POST"])
@login_required
def add_product():
    t = translator()
    user = get_current_user()
    if user["role"] not in ("entrepreneur", "admin"):
        flash(t("msg_role_forbidden"), "error")
        return redirect(url_for("modules.products"))

    name = request.form.get("name", "").strip()
    description = request.form.get("description", "").strip()
    category = request.form.get("category", PRODUCT_CATEGORIES[0]).strip()
    price_raw = request.form.get("price", "0").strip()
    unit = request.form.get("unit", "per item").strip() or "per item"

    if not name or not description or not price_raw:
        flash(t("msg_fill_required"), "error")
        return redirect(request.referrer or url_for("modules.products"))

    try:
        price = float(price_raw)
        if price <= 0:
            raise ValueError
    except ValueError:
        flash(t("msg_fill_required"), "error")
        return redirect(request.referrer or url_for("modules.products"))

    image_url = "/static/images/prod_tote.svg"
    if "image" in request.files:
        uploaded = save_uploaded_file(
            request.files["image"],
            Config.PRODUCT_UPLOAD_FOLDER,
            Config.ALLOWED_IMAGE_EXTENSIONS,
            "/static/uploads/products",
        )
        if uploaded:
            image_url = uploaded

    conn = get_db()
    conn.execute(
        """
        INSERT INTO products (seller_id, name, description, category, price, unit, image_path, is_available, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?)
        """,
        (user["id"], name, description, category, price, unit, image_url, datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
    )
    conn.commit()
    conn.close()
    log_activity(user["id"], "Product", f"{user['full_name']} listed product: {name}")
    flash(t("msg_product_added"), "success")
    return redirect(request.referrer or url_for("modules.products"))


@modules_bp.route("/products/<int:product_id>")
def product_detail(product_id):
    conn = get_db()
    product = conn.execute(
        """
        SELECT p.*, u.full_name AS seller_name, u.district AS seller_district,
               u.locality AS seller_locality, u.skills AS seller_skills,
               u.bio AS seller_bio, u.profile_photo AS seller_photo,
               u.verification_status AS seller_verified, u.mobile AS seller_mobile, u.email AS seller_email
        FROM products p
        JOIN users u ON p.seller_id = u.id
        WHERE p.id = ?
        """,
        (product_id,),
    ).fetchone()
    if not product:
        conn.close()
        return render_template("404.html"), 404

    reviews = conn.execute(
        """
        SELECT f.*, u.full_name AS customer_name, u.district AS customer_district
        FROM feedback f
        JOIN users u ON f.customer_id = u.id
        WHERE f.product_id = ?
        ORDER BY f.id DESC
        """,
        (product_id,),
    ).fetchall()
    avg_rating = sum(r["rating"] for r in reviews) / len(reviews) if reviews else 0
    conn.close()

    return render_template(
        "product_detail.html",
        product=product,
        reviews=reviews,
        avg_rating=round(avg_rating, 1),
        masked_phone=mask_phone(product["seller_mobile"]),
        masked_email=mask_email(product["seller_email"]),
    )


@modules_bp.route("/products/<int:product_id>/order", methods=["POST"])
@login_required
def place_order(product_id):
    t = translator()
    user = get_current_user()
    quantity_raw = request.form.get("quantity", "1").strip()
    delivery_address = request.form.get("delivery_address", "").strip()
    notes = request.form.get("notes", "").strip()

    try:
        quantity = max(1, int(quantity_raw))
    except ValueError:
        quantity = 1

    if not delivery_address:
        flash(t("msg_fill_required"), "error")
        return redirect(url_for("modules.product_detail", product_id=product_id))

    conn = get_db()
    product = conn.execute("SELECT * FROM products WHERE id = ? AND is_available = 1", (product_id,)).fetchone()
    if not product:
        conn.close()
        return render_template("404.html"), 404

    total_amount = round(product["price"] * quantity, 2)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn.execute(
        """
        INSERT INTO orders (product_id, customer_id, seller_id, quantity, total_amount, delivery_address, notes, status, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, 'Pending', ?, ?)
        """,
        (product_id, user["id"], product["seller_id"], quantity, total_amount, delivery_address, notes, now, now),
    )
    conn.commit()
    conn.close()
    log_activity(user["id"], "Order", f"{user['full_name']} ordered {quantity} x {product['name']}")
    flash(t("msg_order_placed"), "success")
    return redirect(url_for("modules.orders_module"))


# 6. NEARBY WOMEN TALENT MAP
@modules_bp.route("/modules/talent-map")
def talent_map():
    district = request.args.get("district", "").strip()
    skill = request.args.get("skill", "").strip()
    locality = request.args.get("locality", "").strip()

    sql = """
        SELECT u.*,
               (SELECT COUNT(*) FROM products p WHERE p.seller_id = u.id AND p.is_available = 1) AS product_count
        FROM users u
        WHERE u.role = 'entrepreneur' AND u.is_active = 1
    """
    params = []
    if district:
        sql += " AND u.district = ?"
        params.append(district)
    if skill:
        sql += " AND LOWER(u.skills) LIKE LOWER(?)"
        params.append(f"%{skill}%")
    if locality:
        sql += " AND LOWER(u.locality) LIKE LOWER(?)"
        params.append(f"%{locality}%")

    sql += " ORDER BY (CASE WHEN u.verification_status = 'Approved' THEN 0 ELSE 1 END), u.id ASC"
    conn = get_db()
    rows = conn.execute(sql, params).fetchall()
    conn.close()

    profiles = []
    district_counts = defaultdict(int)
    for r in rows:
        district_counts[r["district"]] += 1
        profiles.append(
            {
                "id": r["id"],
                "full_name": r["full_name"],
                "district": r["district"],
                "locality": r["locality"],
                "skills": r["skills"],
                "experience_years": r["experience_years"],
                "bio": r["bio"],
                "profile_photo": r["profile_photo"],
                "verification_status": r["verification_status"],
                "product_count": r["product_count"],
                "masked_phone": mask_phone(r["mobile"]),
                "masked_email": mask_email(r["email"]),
            }
        )

    # Also compute all district markers for the SVG map
    conn = get_db()
    all_rows = conn.execute("SELECT district, COUNT(*) as cnt FROM users WHERE role = 'entrepreneur' AND is_active = 1 GROUP BY district").fetchall()
    conn.close()
    map_pins = []
    for ar in all_rows:
        coords = DISTRICT_COORDS.get(ar["district"], (50, 50))
        map_pins.append({"district": ar["district"], "count": ar["cnt"], "x": coords[0], "y": coords[1]})

    return render_template(
        "talent_map.html",
        profiles=profiles,
        map_pins=map_pins,
        filters={"district": district, "skill": skill, "locality": locality},
    )


@modules_bp.route("/modules/talent-map/inquire", methods=["POST"])
@login_required
def send_inquiry():
    t = translator()
    user = get_current_user()
    entrepreneur_id = request.form.get("entrepreneur_id", "").strip()
    subject = request.form.get("subject", "").strip()
    message = request.form.get("message", "").strip()

    if not entrepreneur_id or not subject or not message:
        flash(t("msg_fill_required"), "error")
        return redirect(url_for("modules.talent_map"))

    conn = get_db()
    conn.execute(
        "INSERT INTO inquiries (sender_id, entrepreneur_id, subject, message, status, created_at) VALUES (?, ?, ?, ?, 'New', ?)",
        (user["id"], int(entrepreneur_id), subject, message, datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
    )
    conn.commit()
    conn.close()
    log_activity(user["id"], "Inquiry", f"{user['full_name']} sent safe inquiry: {subject}")
    flash(t("msg_inquiry_sent"), "success")
    return redirect(url_for("modules.talent_map"))


# 7. ORDER MANAGEMENT MODULE
@modules_bp.route("/modules/orders")
@login_required
def orders_module():
    user = get_current_user()
    status_filter = request.args.get("status", "").strip()
    conn = get_db()

    base_sql = """
        SELECT o.*, p.name AS product_name, p.image_path AS product_image, p.unit AS product_unit,
               c.full_name AS customer_name, c.district AS customer_district, c.locality AS customer_locality,
               s.full_name AS seller_name, s.district AS seller_district
        FROM orders o
        JOIN products p ON o.product_id = p.id
        JOIN users c ON o.customer_id = c.id
        JOIN users s ON o.seller_id = s.id
    """
    params = []
    if user["role"] == "entrepreneur":
        base_sql += " WHERE o.seller_id = ?"
        params.append(user["id"])
    elif user["role"] == "customer":
        base_sql += " WHERE o.customer_id = ?"
        params.append(user["id"])
    else:
        base_sql += " WHERE 1=1"

    if status_filter:
        base_sql += " AND o.status = ?"
        params.append(status_filter)

    base_sql += " ORDER BY o.id DESC"
    orders = conn.execute(base_sql, params).fetchall()
    conn.close()
    return render_template("orders.html", orders=orders, status_filter=status_filter)


@modules_bp.route("/orders/<int:order_id>/status", methods=["POST"])
@login_required
def update_order_status(order_id):
    t = translator()
    user = get_current_user()
    new_status = request.form.get("status", "").strip()
    if new_status not in ("Pending", "Accepted", "Preparing", "Delivered", "Rejected"):
        flash(t("msg_fill_required"), "error")
        return redirect(request.referrer or url_for("modules.orders_module"))

    conn = get_db()
    order = conn.execute(
        """
        SELECT o.*, p.name AS product_name
        FROM orders o JOIN products p ON o.product_id = p.id
        WHERE o.id = ?
        """,
        (order_id,),
    ).fetchone()
    if not order:
        conn.close()
        return render_template("404.html"), 404

    if user["role"] != "admin" and order["seller_id"] != user["id"]:
        conn.close()
        flash(t("msg_role_forbidden"), "error")
        return redirect(url_for("modules.orders_module"))

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn.execute("UPDATE orders SET status = ?, updated_at = ? WHERE id = ?", (new_status, now, order_id))

    # Automatically log into Seller's Income Tracker when marked Delivered (avoid duplicates)
    if new_status == "Delivered":
        entry_title = f"Order #{order_id} - {order['product_name']}"
        exists = conn.execute(
            "SELECT id FROM income_entries WHERE user_id = ? AND title = ?",
            (order["seller_id"], entry_title),
        ).fetchone()
        if not exists:
            conn.execute(
                """
                INSERT INTO income_entries (user_id, entry_type, title, category, amount, entry_date, notes, created_at)
                VALUES (?, 'income', ?, 'Order Revenue', ?, ?, 'Auto-recorded on order delivery', ?)
                """,
                (order["seller_id"], entry_title, order["total_amount"], datetime.now().strftime("%Y-%m-%d"), now),
            )

    conn.commit()
    conn.close()
    log_activity(user["id"], "OrderStatus", f"Order #{order_id} updated to {new_status}")
    flash(t("msg_order_updated"), "success")
    return redirect(request.referrer or url_for("modules.orders_module"))


# 8. INCOME TRACKER MODULE
@modules_bp.route("/modules/income-tracker")
@login_required
def income_tracker():
    user = get_current_user()
    conn = get_db()
    entries = conn.execute(
        "SELECT * FROM income_entries WHERE user_id = ? ORDER BY entry_date DESC, id DESC",
        (user["id"],),
    ).fetchall()
    conn.close()

    today_str = datetime.now().strftime("%Y-%m-%d")
    month_prefix = datetime.now().strftime("%Y-%m")

    daily_income = sum(e["amount"] for e in entries if e["entry_type"] == "income" and e["entry_date"] == today_str)
    monthly_income = sum(e["amount"] for e in entries if e["entry_type"] == "income" and e["entry_date"].startswith(month_prefix))
    total_earnings = sum(e["amount"] for e in entries if e["entry_type"] == "income")
    total_expenses = sum(e["amount"] for e in entries if e["entry_type"] == "expense")
    estimated_profit = total_earnings - total_expenses

    # Aggregate monthly chart data
    monthly_map = defaultdict(lambda: {"income": 0.0, "expense": 0.0})
    cat_map = defaultdict(float)
    for e in entries:
        ym = e["entry_date"][:7]
        monthly_map[ym][e["entry_type"]] += e["amount"]
        if e["entry_type"] == "income":
            cat_map[e["category"]] += e["amount"]

    sorted_months = sorted(monthly_map.keys())[-6:]
    chart_data = {
        "months": sorted_months if sorted_months else [month_prefix],
        "incomes": [round(monthly_map[m]["income"], 2) for m in sorted_months] if sorted_months else [0],
        "expenses": [round(monthly_map[m]["expense"], 2) for m in sorted_months] if sorted_months else [0],
        "categories": list(cat_map.keys()) if cat_map else ["No Income Yet"],
        "category_values": [round(v, 2) for v in cat_map.values()] if cat_map else [0],
    }

    return render_template(
        "income_tracker.html",
        entries=entries,
        summary={
            "daily_income": round(daily_income, 2),
            "monthly_income": round(monthly_income, 2),
            "total_earnings": round(total_earnings, 2),
            "total_expenses": round(total_expenses, 2),
            "estimated_profit": round(estimated_profit, 2),
        },
        chart_json=json.dumps(chart_data),
        today_str=today_str,
    )


@modules_bp.route("/modules/income-tracker/add", methods=["POST"])
@login_required
def add_income_entry():
    t = translator()
    user = get_current_user()
    entry_type = request.form.get("entry_type", "income").strip()
    title = request.form.get("title", "").strip()
    category = request.form.get("category", "Product Sales").strip()
    amount_raw = request.form.get("amount", "").strip()
    entry_date = request.form.get("entry_date", datetime.now().strftime("%Y-%m-%d")).strip()
    notes = request.form.get("notes", "").strip()

    if entry_type not in ("income", "expense") or not title or not amount_raw:
        flash(t("msg_fill_required"), "error")
        return redirect(url_for("modules.income_tracker"))

    try:
        amount = float(amount_raw)
        if amount <= 0:
            raise ValueError
    except ValueError:
        flash(t("msg_fill_required"), "error")
        return redirect(url_for("modules.income_tracker"))

    conn = get_db()
    conn.execute(
        """
        INSERT INTO income_entries (user_id, entry_type, title, category, amount, entry_date, notes, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (user["id"], entry_type, title, category, amount, entry_date, notes, datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
    )
    conn.commit()
    conn.close()
    log_activity(user["id"], "IncomeTracker", f"{user['full_name']} added {entry_type}: ₹{amount}")
    flash(t("msg_income_added"), "success")
    return redirect(request.referrer or url_for("modules.income_tracker"))


@modules_bp.route("/modules/income-tracker/<int:entry_id>/delete", methods=["POST"])
@login_required
def delete_income_entry(entry_id):
    user = get_current_user()
    conn = get_db()
    conn.execute("DELETE FROM income_entries WHERE id = ? AND user_id = ?", (entry_id, user["id"]))
    conn.commit()
    conn.close()
    return redirect(url_for("modules.income_tracker"))


# 9. TAMIL LEARNING CENTRE
@modules_bp.route("/modules/learning-centre")
def learning_centre():
    category = request.args.get("category", "").strip()
    lang_tag = request.args.get("lang_tag", "").strip()
    q = request.args.get("q", "").strip()

    sql = "SELECT * FROM learning_resources WHERE 1=1"
    params = []
    if category:
        sql += " AND category = ?"
        params.append(category)
    if lang_tag:
        sql += " AND LOWER(language_tag) LIKE LOWER(?)"
        params.append(f"%{lang_tag}%")
    if q:
        sql += " AND (LOWER(title_en) LIKE LOWER(?) OR LOWER(title_ta) LIKE LOWER(?) OR LOWER(summary_en) LIKE LOWER(?))"
        params.extend([f"%{q}%", f"%{q}%", f"%{q}%"])
    sql += " ORDER BY id ASC"

    conn = get_db()
    resources = conn.execute(sql, params).fetchall()
    user = get_current_user()
    completed_ids = set()
    if user:
        rows = conn.execute("SELECT resource_id FROM learning_progress WHERE user_id = ?", (user["id"],)).fetchall()
        completed_ids = {r["resource_id"] for r in rows}
    conn.close()

    return render_template(
        "learning_centre.html",
        resources=resources,
        completed_ids=completed_ids,
        filters={"category": category, "lang_tag": lang_tag, "q": q},
    )


@modules_bp.route("/modules/learning-centre/<int:resource_id>/complete", methods=["POST"])
@login_required
def complete_lesson(resource_id):
    user = get_current_user()
    conn = get_db()
    conn.execute(
        "INSERT OR IGNORE INTO learning_progress (user_id, resource_id, completed_at) VALUES (?, ?, ?)",
        (user["id"], resource_id, datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
    )
    conn.commit()
    conn.close()
    return redirect(request.referrer or url_for("modules.learning_centre"))


# 10. TRUST AND SKILL VERIFICATION
@modules_bp.route("/modules/verification")
@login_required
def verification():
    user = get_current_user()
    conn = get_db()
    submissions = conn.execute(
        "SELECT * FROM verifications WHERE user_id = ? ORDER BY id DESC",
        (user["id"],),
    ).fetchall()
    conn.close()
    return render_template("verification.html", submissions=submissions)


@modules_bp.route("/modules/verification/submit", methods=["POST"])
@login_required
def submit_verification():
    t = translator()
    user = get_current_user()
    skill_name = request.form.get("skill_name", "").strip()
    work_sample_desc = request.form.get("work_sample_desc", "").strip()

    if not skill_name or not work_sample_desc:
        flash(t("msg_fill_required"), "error")
        return redirect(url_for("modules.verification"))

    sample_url = ""
    cert_url = ""
    if "work_sample_file" in request.files:
        sample_url = save_uploaded_file(
            request.files["work_sample_file"],
            Config.VERIFICATION_UPLOAD_FOLDER,
            Config.ALLOWED_DOC_EXTENSIONS,
            "/static/uploads/verification",
        )
    if "certificate_file" in request.files:
        cert_url = save_uploaded_file(
            request.files["certificate_file"],
            Config.VERIFICATION_UPLOAD_FOLDER,
            Config.ALLOWED_DOC_EXTENSIONS,
            "/static/uploads/verification",
        )

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = get_db()
    conn.execute(
        """
        INSERT INTO verifications (user_id, skill_name, work_sample_desc, work_sample_file, certificate_file, status, submitted_at)
        VALUES (?, ?, ?, ?, ?, 'Pending', ?)
        """,
        (user["id"], skill_name, work_sample_desc, sample_url, cert_url, now),
    )
    conn.execute("UPDATE users SET verification_status = 'Pending' WHERE id = ?", (user["id"],))
    conn.commit()
    conn.close()

    log_activity(user["id"], "Verification", f"{user['full_name']} submitted {skill_name} for verification")
    flash(t("msg_verification_submitted"), "success")
    return redirect(url_for("modules.verification"))


# 11. PERSONALIZED SKILL GROWTH
SKILL_RECOMMENDATION_MAP = {
    "Tailoring & Blouse Stitching": {
        "related_en": ["Bridal Aari & Maggam Embroidery", "Boutique Pattern Grading", "Cotton Eco-Bag Production"],
        "related_ta": ["மணப்பெண் ஆரி & மக்கும் எம்பிராய்டரி", "பூட்டிக் அளவு வடிவமைப்பு", "பருத்திப் பை தயாரிப்பு"],
        "path_en": ["Master custom bridal measurements", "Add Aari border upsells (+40% price)", "Launch WhatsApp Boutique Catalog"],
        "path_ta": ["துல்லிய மணப்பெண் அளவு எடுத்தல்", "ஆரி பார்டர் கூடுதல் மதிப்பு (+40% வருமானம்)", "வாட்ஸ்அப் பூட்டிக் கேட்டலாக் தொடங்குதல்"],
        "lesson_cats": ["Tailoring", "Digital Marketing", "Business Management"],
    },
    "Aari & Hand Embroidery": {
        "related_en": ["Zardozi & Bead Tassels", "Saree Pre-Pleating & Box Folding", "Custom Bridal Trousseau Sets"],
        "related_ta": ["ஜர்தோசி & குஞ்சம் வேலைப்பாடு", "சேலை ப்ரீ-ப்ளீட்டிங்", "மணப்பெண் பரிசுத் தொகுப்பு"],
        "path_en": ["Standardize 5 signature motif designs", "Bundle blouse + saree tassels", "Collaborate with local bridal studios"],
        "path_ta": ["5 சிறப்பு வடிவமைப்புகளைத் தயார் செய்க", "பிளவுஸ் + சேலை குஞ்சம் இணைத்து விற்பனை", "உள்ளூர் மணப்பெண் நிலையங்களுடன் இணைதல்"],
        "lesson_cats": ["Tailoring", "Digital Marketing"],
    },
    "Traditional Cooking & Pickles": {
        "related_en": ["Millet Value-Added Snacks", "Ready-to-Mix Masala Powders", "FSSAI Basic Food Hygiene & Labelling"],
        "related_ta": ["சிறுதானிய தின்பண்டங்கள்", "இன்ஸ்டன்ட் மசாலா பொடிகள்", "FSSAI உணவு சுகாதாரம் & லேபிளிங்"],
        "path_en": ["Obtain free/low-cost FSSAI Basic Registration", "Upgrade to airtight tamper-proof jars", "Introduce festive gift hampers"],
        "path_ta": ["FSSAI அடிப்படைப் பதிவு பெறுதல்", "காற்றுப் புகாத கண்ணாடி/சீல் பேக்கிங்", "பண்டிகை பரிசுத் தொகுப்பு அறிமுகம்"],
        "lesson_cats": ["Cooking", "Business Management"],
    },
    "Millet Bakery & Snacks": {
        "related_en": ["Karupatti & Jaggery Confectionery", "Diabetic-Friendly Snack Boxes", "Corporate Tea-Time Packs"],
        "related_ta": ["கருப்பட்டி இனிப்பு வகைகள்", "சர்க்கரை இல்லா ஆரோக்கிய சிற்றுண்டி", "அலுவலக மாலை சிற்றுண்டி பேக்"],
        "path_en": ["Standardize 100g/250g nutrition packs", "Partner with organic stores & schools", "Offer monthly subscription snack boxes"],
        "path_ta": ["100g/250g ஊட்டச்சத்து பேக்குகள்", "இயற்கை அங்காடிகளுடன் இணைதல்", "மாதாந்திர சிற்றுண்டி சந்தா திட்டம்"],
        "lesson_cats": ["Cooking", "Digital Marketing"],
    },
    "Palm Leaf & Bamboo Craft": {
        "related_en": ["Natural Botanical Dyeing", "Eco Wedding Thamboolam Baskets", "Corporate Conference Folders"],
        "related_ta": ["இயற்கை சாயம் ஏற்றுதல்", "திருமண தாம்பூலக் கூடைகள்", "சுற்றுச்சூழல் நட்பு பரிசுப் பெட்டிகள்"],
        "path_en": ["Adopt turmeric/indigo natural dyes", "Form SHG bulk production team", "Target Chennai/Coimbatore wedding planners"],
        "path_ta": ["மஞ்சள்/அவுரி இயற்கை சாயம்", "குழுவாக மொத்த உற்பத்தி செய்தல்", "திருமண ஏற்பாட்டாளர்களுடன் இணைதல்"],
        "lesson_cats": ["Handicraft", "Business Management"],
    },
    "Terracotta & Pottery": {
        "related_en": ["Hand-Painted Clay Jewellery", "Indoor Succulent Planters", "Festive Karthigai & Diwali Diyas"],
        "related_ta": ["கைவண்ண டெரகோட்டா நகைகள்", "வீட்டுச் செடி மண் தொட்டிகள்", "கார்த்திகை & தீபாவளி அகல் விளக்குகள்"],
        "path_en": ["Create lightweight earring sets", "Use bubble-wrap safe courier boxes", "Launch seasonal Diwali pre-order packs"],
        "path_ta": ["இலகுரக காதணி தொகுப்புகள்", "பாதுகாப்பான கூரியர் பேக்கிங்", "தீபாவளி முன்பதிவுத் தொகுப்புகள்"],
        "lesson_cats": ["Handicraft", "Digital Marketing"],
    },
    "Herbal Soap & Candle Making": {
        "related_en": ["Soy & Beeswax Aroma Candles", "Herbal Hair Oil & Bath Powders", "Eco Spa Gift Boxes"],
        "related_ta": ["நறுமண மெழுகுவர்த்திகள்", "மூலிகை எண்ணெய் & குளியல் பொடி", "இயற்கை ஸ்பா பரிசுப் பெட்டி"],
        "path_en": ["Document natural ingredient benefits", "Test pH & 4-week curing logs", "Bundle 3-soap trial gift boxes"],
        "path_ta": ["மூலிகை நன்மைகளை லேபிளில் சேர்த்தல்", "pH மற்றும் உலர்த்தும் தரப் பரிசோதனை", "3 சோப்பு பரிசுத் தொகுப்பு உருவாக்குதல்"],
        "lesson_cats": ["Skill Development", "Digital Marketing"],
    },
}


@modules_bp.route("/modules/skill-growth")
def skill_growth():
    user = get_current_user()
    selected_skill = request.args.get("skill", "").strip()
    detected_skills = []
    if user and user["skills"]:
        detected_skills = [s.strip() for s in user["skills"].split(",") if s.strip()]
    if not selected_skill:
        selected_skill = detected_skills[0] if detected_skills else "Tailoring & Blouse Stitching"

    rec = SKILL_RECOMMENDATION_MAP.get(selected_skill)
    if not rec:
        # Match partial key or fallback
        for k, v in SKILL_RECOMMENDATION_MAP.items():
            if selected_skill.lower() in k.lower() or k.lower() in selected_skill.lower():
                rec = v
                break
        if not rec:
            rec = SKILL_RECOMMENDATION_MAP["Tailoring & Blouse Stitching"]

    conn = get_db()
    placeholders = ",".join("?" for _ in rec["lesson_cats"])
    suggested_lessons = conn.execute(
        f"SELECT * FROM learning_resources WHERE category IN ({placeholders}) ORDER BY id ASC",
        rec["lesson_cats"],
    ).fetchall()
    conn.close()

    return render_template(
        "skill_growth.html",
        selected_skill=selected_skill,
        detected_skills=detected_skills,
        recommendation=rec,
        suggested_lessons=suggested_lessons,
        skill_keys=list(SKILL_RECOMMENDATION_MAP.keys()),
    )


# 12. WOMEN GROUP COLLABORATION
@modules_bp.route("/modules/groups")
def groups():
    user = get_current_user()
    conn = get_db()
    group_rows = conn.execute(
        """
        SELECT g.*, u.full_name AS creator_name,
               (SELECT COUNT(*) FROM group_members gm WHERE gm.group_id = g.id) AS member_count
        FROM groups g
        JOIN users u ON g.created_by = u.id
        ORDER BY g.id DESC
        """
    ).fetchall()

    joined_ids = set()
    if user:
        jrows = conn.execute("SELECT group_id FROM group_members WHERE user_id = ?", (user["id"],)).fetchall()
        joined_ids = {r["group_id"] for r in jrows}

    group_members_map = {}
    for g in group_rows:
        mrows = conn.execute(
            """
            SELECT u.full_name, u.skills, u.district, gm.role_in_group
            FROM group_members gm
            JOIN users u ON gm.user_id = u.id
            WHERE gm.group_id = ?
            """,
            (g["id"],),
        ).fetchall()
        group_members_map[g["id"]] = mrows

    activities = conn.execute(
        """
        SELECT ga.*, g.name AS group_name, u.full_name AS author_name, u.district AS author_district
        FROM group_activities ga
        JOIN groups g ON ga.group_id = g.id
        JOIN users u ON ga.user_id = u.id
        ORDER BY ga.id DESC
        LIMIT 15
        """
    ).fetchall()
    conn.close()

    return render_template(
        "groups.html",
        groups=group_rows,
        joined_ids=joined_ids,
        group_members_map=group_members_map,
        activities=activities,
    )


@modules_bp.route("/modules/groups/create", methods=["POST"])
@login_required
def create_group():
    t = translator()
    user = get_current_user()
    name = request.form.get("name", "").strip()
    district = request.form.get("district", user["district"]).strip()
    focus_skills = request.form.get("focus_skills", "").strip()
    description = request.form.get("description", "").strip()

    if not name or not focus_skills or not description:
        flash(t("msg_fill_required"), "error")
        return redirect(url_for("modules.groups"))

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO groups (name, district, focus_skills, description, created_by, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (name, district, focus_skills, description, user["id"], now),
    )
    gid = cur.lastrowid
    conn.execute(
        "INSERT INTO group_members (group_id, user_id, role_in_group, joined_at) VALUES (?, ?, 'Group Lead', ?)",
        (gid, user["id"], now),
    )
    conn.commit()
    conn.close()
    log_activity(user["id"], "Group", f"{user['full_name']} created group: {name}")
    flash(t("msg_group_created"), "success")
    return redirect(url_for("modules.groups"))


@modules_bp.route("/modules/groups/<int:group_id>/join", methods=["POST"])
@login_required
def join_group(group_id):
    t = translator()
    user = get_current_user()
    conn = get_db()
    conn.execute(
        "INSERT OR IGNORE INTO group_members (group_id, user_id, role_in_group, joined_at) VALUES (?, ?, 'Member', ?)",
        (group_id, user["id"], datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
    )
    conn.commit()
    conn.close()
    flash(t("msg_group_joined"), "success")
    return redirect(url_for("modules.groups"))


@modules_bp.route("/modules/groups/<int:group_id>/leave", methods=["POST"])
@login_required
def leave_group(group_id):
    t = translator()
    user = get_current_user()
    conn = get_db()
    conn.execute("DELETE FROM group_members WHERE group_id = ? AND user_id = ?", (group_id, user["id"]))
    conn.commit()
    conn.close()
    flash(t("msg_group_left"), "success")
    return redirect(url_for("modules.groups"))


@modules_bp.route("/modules/groups/<int:group_id>/activity", methods=["POST"])
@login_required
def add_group_activity(group_id):
    t = translator()
    user = get_current_user()
    activity_type = request.form.get("activity_type", "Opportunity").strip()
    title = request.form.get("title", "").strip()
    details = request.form.get("details", "").strip()

    if not title or not details:
        flash(t("msg_fill_required"), "error")
        return redirect(url_for("modules.groups"))

    conn = get_db()
    conn.execute(
        "INSERT INTO group_activities (group_id, user_id, activity_type, title, details, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (group_id, user["id"], activity_type, title, details, datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
    )
    conn.commit()
    conn.close()
    flash(t("btn_submit") + "!", "success")
    return redirect(url_for("modules.groups"))


# 13. SMART PRICING CALCULATOR
@modules_bp.route("/modules/price-calculator")
def price_calculator():
    market_benchmarks = [
        {"category": "Tailoring & Embroidery", "local_range": "₹450 – ₹900", "online_range": "₹950 – ₹2,500", "note": "Aari work & custom bridal finishes command 2x margin"},
        {"category": "Homemade Food & Pickles", "local_range": "₹160 – ₹260 / 500g", "online_range": "₹280 – ₹450 / 500g", "note": "Glass jars & cold-pressed oil justify premium pricing"},
        {"category": "Millet & Traditional Snacks", "local_range": "₹180 – ₹280 / box", "online_range": "₹320 – ₹480 / box", "note": "Karupatti & ghee variants sell well in urban Chennai/Coimbatore"},
        {"category": "Palm Leaf & Basket Weaving", "local_range": "₹140 – ₹220 / pc", "online_range": "₹250 – ₹520 / pc", "note": "Natural dyed wedding return gift sets have strong bulk demand"},
        {"category": "Organic Soaps & Cosmetics", "local_range": "₹75 – ₹110 / bar", "online_range": "₹120 – ₹220 / bar", "note": "Pack of 3 gift boxes lowers shipping cost per bar"},
        {"category": "Jewellery & Accessories", "local_range": "₹220 – ₹380 / set", "online_range": "₹420 – ₹850 / set", "note": "Lightweight terracotta & festive colours boost conversions"},
    ]
    return render_template("price_calculator.html", market_benchmarks=market_benchmarks)


# 14. FUTURE BUSINESS GROWTH
@modules_bp.route("/modules/business-growth")
def business_growth():
    user = get_current_user()
    conn = get_db()

    if user and user["role"] == "entrepreneur":
        top_products = conn.execute(
            """
            SELECT p.name, p.category, COALESCE(SUM(o.quantity), 0) AS units_sold,
                   COALESCE(SUM(o.total_amount), 0) AS revenue
            FROM products p
            LEFT JOIN orders o ON o.product_id = p.id AND o.status != 'Rejected'
            WHERE p.seller_id = ?
            GROUP BY p.id
            ORDER BY revenue DESC, units_sold DESC
            LIMIT 5
            """,
            (user["id"],),
        ).fetchall()
        order_stats = conn.execute(
            """
            SELECT COUNT(*) AS total_orders,
                   COALESCE(SUM(CASE WHEN status != 'Rejected' THEN total_amount ELSE 0 END), 0) AS total_revenue
            FROM orders WHERE seller_id = ?
            """,
            (user["id"],),
        ).fetchone()
        goal = conn.execute("SELECT * FROM business_goals WHERE user_id = ?", (user["id"],)).fetchone()
    else:
        top_products = conn.execute(
            """
            SELECT p.name, p.category, COALESCE(SUM(o.quantity), 0) AS units_sold,
                   COALESCE(SUM(o.total_amount), 0) AS revenue
            FROM products p
            LEFT JOIN orders o ON o.product_id = p.id AND o.status != 'Rejected'
            GROUP BY p.id
            ORDER BY revenue DESC, units_sold DESC
            LIMIT 5
            """
        ).fetchall()
        order_stats = conn.execute(
            """
            SELECT COUNT(*) AS total_orders,
                   COALESCE(SUM(CASE WHEN status != 'Rejected' THEN total_amount ELSE 0 END), 0) AS total_revenue
            FROM orders
            """
        ).fetchone()
        goal = {"month_label": datetime.now().strftime("%B %Y"), "target_revenue": 12000.0, "target_orders": 20}

    conn.close()

    seasonal_plan = [
        {"season": "Pongal & Harvest (Jan)", "season_ta": "பொங்கல் & அறுவடை (ஜனவரி)", "items": "Millet sweets, sugarcane motif cotton bags, clay pongal pots, festive blouses", "items_ta": "சிறுதானிய இனிப்புகள், பருத்திப் பைகள், மண் பானைகள், பண்டிகை பிளவுஸ்கள்"},
        {"season": "Chithirai & Wedding Season (Apr–Jun)", "season_ta": "சித்திரை & திருமண காலம் (ஏப்ரல்–ஜூன்)", "items": "Bridal Aari blouses, palm-leaf thamboolam baskets, organic henna cones", "items_ta": "மணப்பெண் ஆரி பிளவுஸ், தாம்பூலப் பனை கூடைகள், இயற்கை மருதாணி"},
        {"season": "Navaratri Golu & Diwali (Oct–Nov)", "season_ta": "நவராத்திரி கொலு & தீபாவளி (அக்–நவ)", "items": "Painted clay diyas, terracotta jewellery, herbal soap hampers, homemade snacks", "items_ta": "வண்ண அகல் விளக்குகள், டெரகோட்டா நகைகள், மூலிகை சோப்பு & தின்பண்டப் பெட்டிகள்"},
        {"season": "School Reopening & Corporate Gifting (Jun / Dec)", "season_ta": "பள்ளி & நிறுவனப் பரிசுக் காலம் (ஜூன் / டிச)", "items": "Quilted cotton lunch bags, bulk eco stationery pouches, dry snack boxes", "items_ta": "பருத்தி உணவுப் பைகள், கைவினை பவுச்கள், சிறுதானியப் பெட்டிகள்"},
    ]

    target_rev = goal["target_revenue"] if goal else 12000.0
    target_ord = goal["target_orders"] if goal else 20
    rev_pct = min(100, round((order_stats["total_revenue"] / target_rev) * 100, 1)) if target_rev else 0
    ord_pct = min(100, round((order_stats["total_orders"] / target_ord) * 100, 1)) if target_ord else 0

    return render_template(
        "business_growth.html",
        top_products=top_products,
        order_stats=order_stats,
        goal=goal,
        rev_pct=rev_pct,
        ord_pct=ord_pct,
        seasonal_plan=seasonal_plan,
    )


@modules_bp.route("/modules/business-growth/goal", methods=["POST"])
@login_required
def save_business_goal():
    t = translator()
    user = get_current_user()
    month_label = request.form.get("month_label", datetime.now().strftime("%B %Y")).strip()
    try:
        target_revenue = max(1000.0, float(request.form.get("target_revenue", 15000)))
        target_orders = max(1, int(request.form.get("target_orders", 25)))
    except ValueError:
        flash(t("msg_fill_required"), "error")
        return redirect(url_for("modules.business_growth"))

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = get_db()
    conn.execute(
        """
        INSERT INTO business_goals (user_id, month_label, target_revenue, target_orders, updated_at)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(user_id) DO UPDATE SET
            month_label = excluded.month_label,
            target_revenue = excluded.target_revenue,
            target_orders = excluded.target_orders,
            updated_at = excluded.updated_at
        """,
        (user["id"], month_label, target_revenue, target_orders, now),
    )
    conn.commit()
    conn.close()
    flash(t("msg_goal_saved"), "success")
    return redirect(url_for("modules.business_growth"))


# 15. CUSTOMER FEEDBACK AND RATING
@modules_bp.route("/modules/feedback")
def feedback():
    user = get_current_user()
    conn = get_db()
    products_list = conn.execute(
        "SELECT p.id, p.name, u.full_name AS seller_name FROM products p JOIN users u ON p.seller_id = u.id WHERE p.is_available = 1 ORDER BY p.name ASC"
    ).fetchall()

    reviews = conn.execute(
        """
        SELECT f.*, p.name AS product_name, s.full_name AS seller_name, c.full_name AS customer_name, c.district AS customer_district
        FROM feedback f
        JOIN products p ON f.product_id = p.id
        JOIN users s ON f.seller_id = s.id
        JOIN users c ON f.customer_id = c.id
        ORDER BY f.id DESC
        """
    ).fetchall()

    # Seller feedback analytics (for logged-in entrepreneur, or platform summary)
    seller_reviews = [r for r in reviews if user and user["role"] == "entrepreneur" and r["seller_id"] == user["id"]]
    scope_reviews = seller_reviews if (user and user["role"] == "entrepreneur") else reviews
    total_rev = len(scope_reviews)
    avg_rating = round(sum(r["rating"] for r in scope_reviews) / total_rev, 1) if total_rev else 0.0
    star_counts = {i: sum(1 for r in scope_reviews if r["rating"] == i) for i in range(5, 0, -1)}
    conn.close()

    return render_template(
        "feedback.html",
        products_list=products_list,
        reviews=reviews,
        scope_reviews=scope_reviews,
        avg_rating=avg_rating,
        total_rev=total_rev,
        star_counts=star_counts,
    )


@modules_bp.route("/modules/feedback/submit", methods=["POST"])
@login_required
def submit_feedback():
    t = translator()
    user = get_current_user()
    product_id = request.form.get("product_id", "").strip()
    rating_raw = request.form.get("rating", "5").strip()
    review_text = request.form.get("review_text", "").strip()
    suggestion_text = request.form.get("suggestion_text", "").strip()

    if not product_id or not review_text:
        flash(t("msg_fill_required"), "error")
        return redirect(url_for("modules.feedback"))

    try:
        rating = min(5, max(1, int(rating_raw)))
        pid = int(product_id)
    except ValueError:
        flash(t("msg_fill_required"), "error")
        return redirect(url_for("modules.feedback"))

    conn = get_db()
    prod = conn.execute("SELECT seller_id FROM products WHERE id = ?", (pid,)).fetchone()
    if not prod:
        conn.close()
        return render_template("404.html"), 404

    conn.execute(
        """
        INSERT INTO feedback (product_id, seller_id, customer_id, rating, review_text, suggestion_text, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (pid, prod["seller_id"], user["id"], rating, review_text, suggestion_text, datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
    )
    conn.commit()
    conn.close()
    log_activity(user["id"], "Feedback", f"{user['full_name']} rated product #{pid} ({rating} stars)")
    flash(t("msg_feedback_saved"), "success")
    return redirect(request.referrer or url_for("modules.feedback"))


# 16. GOVERNMENT, NGO AND PRIVATE SUPPORT
@modules_bp.route("/modules/support-schemes")
def support_schemes():
    provider = request.args.get("provider", "").strip()
    q = request.args.get("q", "").strip()
    sql = "SELECT * FROM support_schemes WHERE 1=1"
    params = []
    if provider:
        sql += " AND provider_type = ?"
        params.append(provider)
    if q:
        sql += " AND (LOWER(name_en) LIKE LOWER(?) OR LOWER(name_ta) LIKE LOWER(?) OR LOWER(benefit_en) LIKE LOWER(?))"
        params.extend([f"%{q}%", f"%{q}%", f"%{q}%"])
    sql += " ORDER BY id ASC"
    conn = get_db()
    schemes = conn.execute(sql, params).fetchall()
    conn.close()
    return render_template("support_schemes.html", schemes=schemes, filters={"provider": provider, "q": q})


# 17. JOB OPPORTUNITIES
@modules_bp.route("/modules/jobs")
def jobs():
    job_type = request.args.get("job_type", "").strip()
    q = request.args.get("q", "").strip()
    location = request.args.get("location", "").strip()

    sql = "SELECT * FROM jobs WHERE 1=1"
    params = []
    if job_type:
        sql += " AND job_type = ?"
        params.append(job_type)
    if location:
        sql += " AND LOWER(location) LIKE LOWER(?)"
        params.append(f"%{location}%")
    if q:
        sql += " AND (LOWER(title) LIKE LOWER(?) OR LOWER(organization) LIKE LOWER(?) OR LOWER(qualification) LIKE LOWER(?))"
        params.extend([f"%{q}%", f"%{q}%", f"%{q}%"])
    sql += " ORDER BY id ASC"

    conn = get_db()
    job_rows = conn.execute(sql, params).fetchall()
    conn.close()
    return render_template("jobs.html", jobs=job_rows, filters={"job_type": job_type, "q": q, "location": location})
