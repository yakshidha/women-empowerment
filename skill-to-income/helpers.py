import os
import uuid
from functools import wraps
from datetime import datetime
from flask import session, redirect, url_for, flash, request
from werkzeug.utils import secure_filename
from database import get_db
from translations import get_translator


def current_lang():
    lang = session.get("lang") or request.cookies.get("site_lang") or "en"
    return lang if lang in ("en", "ta") else "en"


def translator():
    t, _, _, _ = get_translator(current_lang())
    return t


def get_current_user():
    uid = session.get("user_id")
    if not uid:
        return None
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()
    conn.close()
    if not user or not user["is_active"]:
        session.clear()
        return None
    return user


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = get_current_user()
        if not user:
            t = translator()
            flash(t("msg_auth_required"), "warning")
            return redirect(url_for("auth.login", next=request.path))
        return fn(*args, **kwargs)

    return wrapper


def role_required(*roles):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user = get_current_user()
            t = translator()
            if not user:
                flash(t("msg_auth_required"), "warning")
                return redirect(url_for("auth.login", next=request.path))
            if user["role"] not in roles:
                flash(t("msg_role_forbidden"), "error")
                return redirect(url_for("dashboards.dashboard_home"))
            return fn(*args, **kwargs)

        return wrapper

    return decorator


def allowed_file(filename, allowed_exts):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in allowed_exts


def save_uploaded_file(file_obj, folder, allowed_exts, url_prefix):
    if not file_obj or not file_obj.filename:
        return ""
    if not allowed_file(file_obj.filename, allowed_exts):
        return ""
    safe = secure_filename(file_obj.filename)
    unique = f"{uuid.uuid4().hex[:10]}_{safe}"
    os.makedirs(folder, exist_ok=True)
    full_path = os.path.join(folder, unique)
    file_obj.save(full_path)
    return f"{url_prefix}/{unique}"


def mask_phone(phone: str) -> str:
    if not phone or len(phone) < 6:
        return "******"
    return f"+91 {phone[:2]}*****{phone[-3:]}"


def mask_email(email: str) -> str:
    if not email or "@" not in email:
        return "***@***"
    local, domain = email.split("@", 1)
    prefix = local[:2] if len(local) >= 2 else local[:1]
    return f"{prefix}***@{domain}"


def log_activity(user_id, action_type, description):
    conn = get_db()
    conn.execute(
        "INSERT INTO activity_logs (user_id, action_type, description, created_at) VALUES (?, ?, ?, ?)",
        (user_id, action_type, description, datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
    )
    conn.commit()
    conn.close()
