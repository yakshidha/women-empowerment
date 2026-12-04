from datetime import timedelta
from flask import Flask, render_template
from config import Config, TAMIL_NADU_DISTRICTS, PRODUCT_CATEGORIES, SKILL_OPTIONS, DISTRICT_COORDS
from database import init_db
from helpers import current_lang, get_current_user
from translations import get_translator
from routes_auth import auth_bp
from routes_modules import modules_bp
from routes_dashboards import dashboards_bp


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    app.permanent_session_lifetime = timedelta(days=14)
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

    init_db()

    app.register_blueprint(auth_bp)
    app.register_blueprint(modules_bp)
    app.register_blueprint(dashboards_bp)

    @app.context_processor
    def inject_globals():
        lang = current_lang()
        t, t_cat, t_dist, t_status = get_translator(lang)
        return {
            "t": t,
            "t_cat": t_cat,
            "t_dist": t_dist,
            "t_status": t_status,
            "current_lang": lang,
            "current_user": get_current_user(),
            "districts": TAMIL_NADU_DISTRICTS,
            "categories": PRODUCT_CATEGORIES,
            "skills_list": SKILL_OPTIONS,
            "district_coords": DISTRICT_COORDS,
        }

    @app.errorhandler(404)
    def not_found(e):
        return render_template("404.html"), 404

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
