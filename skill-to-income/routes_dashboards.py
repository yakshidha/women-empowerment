from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash
from database import get_db
from helpers import translator, get_current_user, login_required, role_required, log_activity

dashboards_bp = Blueprint("dashboards", __name__)


@dashboards_bp.route("/dashboard")
@login_required
def dashboard_home():
    user = get_current_user()
    if user["role"] == "entrepreneur":
        return redirect(url_for("dashboards.entrepreneur_dashboard"))
    if user["role"] == "customer":
        return redirect(url_for("dashboards.customer_dashboard"))
    return redirect(url_for("dashboards.admin_dashboard"))


@dashboards_bp.route("/dashboard/entrepreneur")
@role_required("entrepreneur", "admin")
def entrepreneur_dashboard():
    user = get_current_user()
    conn = get_db()
    my_products = conn.execute(
        "SELECT * FROM products WHERE seller_id = ? ORDER BY id DESC", (user["id"],)
    ).fetchall()
    my_orders = conn.execute(
        """
        SELECT o.*, p.name AS product_name, c.full_name AS customer_name, c.district AS customer_district
        FROM orders o
        JOIN products p ON o.product_id = p.id
        JOIN users c ON o.customer_id = c.id
        WHERE o.seller_id = ?
        ORDER BY o.id DESC
        """,
        (user["id"],),
    ).fetchall()
    income_rows = conn.execute(
        "SELECT * FROM income_entries WHERE user_id = ? ORDER BY entry_date DESC, id DESC", (user["id"],)
    ).fetchall()
    verifications = conn.execute(
        "SELECT * FROM verifications WHERE user_id = ? ORDER BY id DESC", (user["id"],)
    ).fetchall()
    my_reviews = conn.execute(
        """
        SELECT f.*, p.name AS product_name, c.full_name AS customer_name
        FROM feedback f
        JOIN products p ON f.product_id = p.id
        JOIN users c ON f.customer_id = c.id
        WHERE f.seller_id = ?
        ORDER BY f.id DESC
        """,
        (user["id"],),
    ).fetchall()
    inquiries = conn.execute(
        """
        SELECT i.*, u.full_name AS sender_name, u.district AS sender_district
        FROM inquiries i
        JOIN users u ON i.sender_id = u.id
        WHERE i.entrepreneur_id = ?
        ORDER BY i.id DESC
        """,
        (user["id"],),
    ).fetchall()
    completed_lessons = conn.execute(
        "SELECT COUNT(*) FROM learning_progress WHERE user_id = ?", (user["id"],)
    ).fetchone()[0]
    goal = conn.execute("SELECT * FROM business_goals WHERE user_id = ?", (user["id"],)).fetchone()
    conn.close()

    total_income = sum(r["amount"] for r in income_rows if r["entry_type"] == "income")
    total_expense = sum(r["amount"] for r in income_rows if r["entry_type"] == "expense")
    est_profit = total_income - total_expense
    pending_orders = sum(1 for o in my_orders if o["status"] == "Pending")

    return render_template(
        "dashboard_entrepreneur.html",
        my_products=my_products,
        my_orders=my_orders,
        verifications=verifications,
        my_reviews=my_reviews,
        inquiries=inquiries,
        completed_lessons=completed_lessons,
        goal=goal,
        metrics={
            "products": len(my_products),
            "pending_orders": pending_orders,
            "total_orders": len(my_orders),
            "total_income": round(total_income, 2),
            "est_profit": round(est_profit, 2),
        },
    )


@dashboards_bp.route("/dashboard/customer")
@role_required("customer", "admin")
def customer_dashboard():
    user = get_current_user()
    conn = get_db()
    my_orders = conn.execute(
        """
        SELECT o.*, p.name AS product_name, p.image_path AS product_image, p.id AS pid,
               s.full_name AS seller_name, s.district AS seller_district, s.verification_status AS seller_verified
        FROM orders o
        JOIN products p ON o.product_id = p.id
        JOIN users s ON o.seller_id = s.id
        WHERE o.customer_id = ?
        ORDER BY o.id DESC
        """,
        (user["id"],),
    ).fetchall()
    recommended_products = conn.execute(
        """
        SELECT p.*, u.full_name AS seller_name, u.district AS seller_district, u.verification_status AS seller_verified
        FROM products p
        JOIN users u ON p.seller_id = u.id
        WHERE p.is_available = 1 AND u.is_active = 1
        ORDER BY (CASE WHEN u.verification_status = 'Approved' THEN 0 ELSE 1 END), p.id DESC
        LIMIT 4
        """
    ).fetchall()
    my_reviews = conn.execute(
        """
        SELECT f.*, p.name AS product_name
        FROM feedback f
        JOIN products p ON f.product_id = p.id
        WHERE f.customer_id = ?
        ORDER BY f.id DESC
        """,
        (user["id"],),
    ).fetchall()
    conn.close()

    return render_template(
        "dashboard_customer.html",
        my_orders=my_orders,
        recommended_products=recommended_products,
        my_reviews=my_reviews,
    )


@dashboards_bp.route("/dashboard/admin")
@role_required("admin")
def admin_dashboard():
    conn = get_db()
    users = conn.execute("SELECT * FROM users ORDER BY id DESC").fetchall()
    products = conn.execute(
        """
        SELECT p.*, u.full_name AS seller_name, u.district AS seller_district
        FROM products p JOIN users u ON p.seller_id = u.id
        ORDER BY p.id DESC
        """
    ).fetchall()
    orders = conn.execute(
        """
        SELECT o.*, p.name AS product_name, c.full_name AS customer_name, s.full_name AS seller_name
        FROM orders o
        JOIN products p ON o.product_id = p.id
        JOIN users c ON o.customer_id = c.id
        JOIN users s ON o.seller_id = s.id
        ORDER BY o.id DESC
        """
    ).fetchall()
    verifications = conn.execute(
        """
        SELECT v.*, u.full_name, u.district, u.locality
        FROM verifications v
        JOIN users u ON v.user_id = u.id
        ORDER BY (CASE WHEN v.status = 'Pending' THEN 0 ELSE 1 END), v.id DESC
        """
    ).fetchall()
    learning_resources = conn.execute("SELECT * FROM learning_resources ORDER BY id DESC").fetchall()
    schemes = conn.execute("SELECT * FROM support_schemes ORDER BY id DESC").fetchall()
    jobs = conn.execute("SELECT * FROM jobs ORDER BY id DESC").fetchall()
    activity_logs = conn.execute("SELECT * FROM activity_logs ORDER BY id DESC LIMIT 20").fetchall()
    conn.close()

    pending_ver_count = sum(1 for v in verifications if v["status"] == "Pending")

    return render_template(
        "dashboard_admin.html",
        users=users,
        products=products,
        orders=orders,
        verifications=verifications,
        learning_resources=learning_resources,
        schemes=schemes,
        jobs=jobs,
        activity_logs=activity_logs,
        stats={
            "users": len(users),
            "products": len(products),
            "orders": len(orders),
            "pending_verifications": pending_ver_count,
        },
    )


@dashboards_bp.route("/admin/users/<int:user_id>/toggle", methods=["POST"])
@role_required("admin")
def admin_toggle_user(user_id):
    current = get_current_user()
    if current["id"] == user_id:
        flash("Cannot deactivate your own admin account.", "warning")
        return redirect(url_for("dashboards.admin_dashboard"))
    conn = get_db()
    target = conn.execute("SELECT is_active, full_name FROM users WHERE id = ?", (user_id,)).fetchone()
    if target:
        new_state = 0 if target["is_active"] else 1
        conn.execute("UPDATE users SET is_active = ? WHERE id = ?", (new_state, user_id))
        conn.commit()
        log_activity(current["id"], "Admin", f"Toggled user {target['full_name']} active={new_state}")
    conn.close()
    return redirect(url_for("dashboards.admin_dashboard"))


@dashboards_bp.route("/admin/products/<int:product_id>/delete", methods=["POST"])
@role_required("admin")
def admin_delete_product(product_id):
    current = get_current_user()
    conn = get_db()
    conn.execute("UPDATE products SET is_available = 0 WHERE id = ?", (product_id,))
    conn.commit()
    conn.close()
    log_activity(current["id"], "Admin", f"Removed product #{product_id}")
    return redirect(url_for("dashboards.admin_dashboard"))


@dashboards_bp.route("/admin/verifications/<int:ver_id>/review", methods=["POST"])
@role_required("admin")
def admin_review_verification(ver_id):
    t = translator()
    current = get_current_user()
    decision = request.form.get("decision", "").strip()
    remarks = request.form.get("admin_remarks", "").strip()

    if decision not in ("Approved", "Rejected"):
        flash(t("msg_fill_required"), "error")
        return redirect(url_for("dashboards.admin_dashboard"))

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = get_db()
    ver = conn.execute("SELECT * FROM verifications WHERE id = ?", (ver_id,)).fetchone()
    if ver:
        conn.execute(
            "UPDATE verifications SET status = ?, admin_remarks = ?, reviewed_at = ? WHERE id = ?",
            (decision, remarks, now, ver_id),
        )
        conn.execute("UPDATE users SET verification_status = ? WHERE id = ?", (decision, ver["user_id"]))
        conn.commit()
        log_activity(current["id"], "Verification", f"Admin {decision} verification #{ver_id}")
        flash(t("msg_verification_approved" if decision == "Approved" else "msg_verification_rejected"), "success")
    conn.close()
    return redirect(url_for("dashboards.admin_dashboard"))


@dashboards_bp.route("/admin/learning/add", methods=["POST"])
@role_required("admin")
def admin_add_learning():
    t = translator()
    current = get_current_user()
    title_en = request.form.get("title_en", "").strip()
    title_ta = request.form.get("title_ta", "").strip() or title_en
    category = request.form.get("category", "Tailoring").strip()
    language_tag = request.form.get("language_tag", "Tamil & English").strip()
    duration = request.form.get("duration", "20 mins").strip()
    summary_en = request.form.get("summary_en", "").strip()
    summary_ta = request.form.get("summary_ta", "").strip() or summary_en
    video_url = request.form.get("video_url", "").strip()

    if not title_en or not summary_en:
        flash(t("msg_fill_required"), "error")
        return redirect(url_for("dashboards.admin_dashboard"))

    conn = get_db()
    conn.execute(
        """
        INSERT INTO learning_resources (title_en, title_ta, category, language_tag, duration, level, summary_en, summary_ta, steps_en, steps_ta, video_url, created_at)
        VALUES (?, ?, ?, ?, ?, 'Beginner', ?, ?, ?, ?, ?, ?)
        """,
        (
            title_en, title_ta, category, language_tag, duration, summary_en, summary_ta,
            "1. Watch the lesson overview.|2. Practice step by step.|3. Apply to your next product.",
            "1. பாட அறிமுகத்தைப் பார்க்கவும்.|2. படிப்படியாகப் பயிற்சி செய்யவும்.|3. உங்கள் அடுத்த தயாரிப்பில் பயன்படுத்தவும்.",
            video_url,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        ),
    )
    conn.commit()
    conn.close()
    log_activity(current["id"], "Admin", f"Added learning resource: {title_en}")
    flash(t("btn_submit") + "!", "success")
    return redirect(url_for("dashboards.admin_dashboard"))


@dashboards_bp.route("/admin/schemes/add", methods=["POST"])
@role_required("admin")
def admin_add_scheme():
    t = translator()
    current = get_current_user()
    name_en = request.form.get("name_en", "").strip()
    name_ta = request.form.get("name_ta", "").strip() or name_en
    provider_type = request.form.get("provider_type", "Tamil Nadu Govt").strip()
    benefit_en = request.form.get("benefit_en", "").strip()
    benefit_ta = request.form.get("benefit_ta", "").strip() or benefit_en
    eligibility_en = request.form.get("eligibility_en", "").strip() or "Check official portal criteria."
    eligibility_ta = request.form.get("eligibility_ta", "").strip() or eligibility_en
    official_url = request.form.get("official_url", "").strip()

    if not name_en or not benefit_en or not official_url:
        flash(t("msg_fill_required"), "error")
        return redirect(url_for("dashboards.admin_dashboard"))

    conn = get_db()
    conn.execute(
        """
        INSERT INTO support_schemes (name_en, name_ta, provider_type, benefit_en, benefit_ta, eligibility_en, eligibility_ta, official_url, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (name_en, name_ta, provider_type, benefit_en, benefit_ta, eligibility_en, eligibility_ta, official_url, datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
    )
    conn.commit()
    conn.close()
    log_activity(current["id"], "Admin", f"Added support scheme: {name_en}")
    flash(t("btn_submit") + "!", "success")
    return redirect(url_for("dashboards.admin_dashboard"))


@dashboards_bp.route("/admin/jobs/add", methods=["POST"])
@role_required("admin")
def admin_add_job():
    t = translator()
    current = get_current_user()
    title = request.form.get("title", "").strip()
    organization = request.form.get("organization", "").strip()
    job_type = request.form.get("job_type", "Private").strip()
    qualification = request.form.get("qualification", "").strip()
    location = request.form.get("location", "").strip()
    salary = request.form.get("salary", "").strip() or "As per norms"
    deadline = request.form.get("deadline", "").strip()
    apply_url = request.form.get("apply_url", "").strip()
    description = request.form.get("description", "").strip() or "Verified opportunity listing."

    if not title or not organization or not qualification or not location or not deadline or not apply_url:
        flash(t("msg_fill_required"), "error")
        return redirect(url_for("dashboards.admin_dashboard"))

    conn = get_db()
    conn.execute(
        """
        INSERT INTO jobs (title, organization, job_type, qualification, location, salary, deadline, apply_url, description, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (title, organization, job_type, qualification, location, salary, deadline, apply_url, description, datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
    )
    conn.commit()
    conn.close()
    log_activity(current["id"], "Admin", f"Added job listing: {title}")
    flash(t("btn_submit") + "!", "success")
    return redirect(url_for("dashboards.admin_dashboard"))
