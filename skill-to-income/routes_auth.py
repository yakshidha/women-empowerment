import re
from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash, session, make_response
from werkzeug.security import generate_password_hash, check_password_hash
from database import get_db
from helpers import translator, get_current_user, log_activity, current_lang

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/set-language/<lang>")
def set_language(lang):
    lang = "ta" if lang == "ta" else "en"
    session["lang"] = lang
    t = translator()
    flash(t("msg_lang_changed"), "success")
    next_url = request.args.get("next") or request.referrer or url_for("modules.index")
    resp = make_response(redirect(next_url))
    resp.set_cookie("site_lang", lang, max_age=60 * 60 * 24 * 365, samesite="Lax")
    return resp


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if get_current_user():
        return redirect(url_for("dashboards.dashboard_home"))

    t = translator()
    if request.method == "POST":
        identifier = request.form.get("identifier", "").strip()
        password = request.form.get("password", "")
        remember = request.form.get("remember") == "on"

        if not identifier or not password:
            flash(t("msg_fill_required"), "error")
            return render_template("login.html", identifier=identifier)

        conn = get_db()
        user = conn.execute(
            "SELECT * FROM users WHERE LOWER(email) = LOWER(?) OR mobile = ?",
            (identifier, identifier),
        ).fetchone()
        conn.close()

        if not user or not check_password_hash(user["password_hash"], password):
            flash(t("msg_login_invalid"), "error")
            return render_template("login.html", identifier=identifier)

        if not user["is_active"]:
            flash(t("msg_account_inactive"), "error")
            return render_template("login.html", identifier=identifier)

        lang = current_lang()
        session.clear()
        session["lang"] = lang
        session["user_id"] = user["id"]
        session["role"] = user["role"]
        session.permanent = remember

        log_activity(user["id"], "Login", f"{user['full_name']} ({user['role']}) logged in")
        flash(t("msg_login_success"), "success")

        next_page = request.args.get("next") or request.form.get("next")
        if next_page and next_page.startswith("/"):
            return redirect(next_page)
        return redirect(url_for("dashboards.dashboard_home"))

    return render_template("login.html", next_page=request.args.get("next", ""))


@auth_bp.route("/forgot-password", methods=["POST"])
def forgot_password():
    t = translator()
    email = request.form.get("email", "").strip()
    mobile = request.form.get("mobile", "").strip()
    new_pw = request.form.get("new_password", "")

    if not email or not mobile or not new_pw:
        flash(t("msg_fill_required"), "error")
        return redirect(url_for("auth.login"))

    if len(new_pw) < 6:
        flash(t("msg_password_short"), "error")
        return redirect(url_for("auth.login"))

    conn = get_db()
    user = conn.execute(
        "SELECT * FROM users WHERE LOWER(email) = LOWER(?) AND mobile = ?",
        (email, mobile),
    ).fetchone()

    if not user:
        conn.close()
        flash(t("msg_pw_reset_fail"), "error")
        return redirect(url_for("auth.login"))

    conn.execute(
        "UPDATE users SET password_hash = ? WHERE id = ?",
        (generate_password_hash(new_pw), user["id"]),
    )
    conn.commit()
    conn.close()

    log_activity(user["id"], "Security", f"{user['full_name']} reset password")
    flash(t("msg_pw_reset_ok"), "success")
    return redirect(url_for("auth.login"))


@auth_bp.route("/signup", methods=["GET", "POST"])
def signup():
    if get_current_user():
        return redirect(url_for("dashboards.dashboard_home"))

    t = translator()
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip()
        mobile = re.sub(r"\D", "", request.form.get("mobile", "").strip())
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        district = request.form.get("district", "Madurai").strip()
        locality = request.form.get("locality", "").strip()
        selected_skills = request.form.getlist("skills_check")
        other_skill = request.form.get("other_skill", "").strip()
        skills_list = [s.strip() for s in selected_skills if s.strip()]
        if other_skill:
            skills_list.append(other_skill)
        skills_str = ", ".join(skills_list)
        account_type = request.form.get("account_type", "").strip()
        terms = request.form.get("terms") == "on"

        form_data = {
            "full_name": full_name,
            "email": email,
            "mobile": mobile,
            "district": district,
            "locality": locality,
            "other_skill": other_skill,
            "account_type": account_type,
        }

        # Strictly block public administrator registration
        if account_type not in ("entrepreneur", "customer"):
            flash(t("msg_admin_blocked"), "error")
            return render_template("signup.html", form_data=form_data)

        if not full_name or not email or not mobile or not password or not locality:
            flash(t("msg_fill_required"), "error")
            return render_template("signup.html", form_data=form_data)

        if not re.fullmatch(r"[6-9]\d{9}", mobile):
            flash(t("msg_invalid_mobile"), "error")
            return render_template("signup.html", form_data=form_data)

        if len(password) < 6:
            flash(t("msg_password_short"), "error")
            return render_template("signup.html", form_data=form_data)

        if password != confirm_password:
            flash(t("msg_password_mismatch"), "error")
            return render_template("signup.html", form_data=form_data)

        if not terms:
            flash(t("msg_terms_required"), "error")
            return render_template("signup.html", form_data=form_data)

        conn = get_db()
        existing = conn.execute(
            "SELECT id FROM users WHERE LOWER(email) = LOWER(?) OR mobile = ?",
            (email, mobile),
        ).fetchone()
        if existing:
            conn.close()
            flash(t("msg_duplicate_user"), "error")
            return render_template("signup.html", form_data=form_data)

        default_photo = (
            "/static/images/avatar_kavitha.svg"
            if account_type == "entrepreneur"
            else "/static/images/avatar_customer.svg"
        )
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cur = conn.execute(
            """
            INSERT INTO users (full_name, email, mobile, password_hash, role, district, locality,
                               skills, experience_years, bio, profile_photo, verification_status, is_active, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, '', ?, 'Not Submitted', 1, ?)
            """,
            (
                full_name,
                email,
                mobile,
                generate_password_hash(password),
                account_type,
                district,
                locality,
                skills_str,
                default_photo,
                now,
            ),
        )
        new_user_id = cur.lastrowid
        conn.commit()
        conn.close()

        lang = current_lang()
        session.clear()
        session["lang"] = lang
        session["user_id"] = new_user_id
        session["role"] = account_type

        log_activity(new_user_id, "Signup", f"New {account_type} registered: {full_name} ({district})")
        flash(t("msg_signup_success"), "success")

        if account_type == "entrepreneur":
            return redirect(url_for("dashboards.entrepreneur_dashboard"))
        return redirect(url_for("dashboards.customer_dashboard"))

    return render_template("signup.html", form_data={})


@auth_bp.route("/logout")
def logout():
    t = translator()
    lang = current_lang()
    user = get_current_user()
    if user:
        log_activity(user["id"], "Logout", f"{user['full_name']} logged out")
    session.clear()
    session["lang"] = lang
    flash(t("msg_logout_success"), "success")
    return redirect(url_for("modules.index"))
