import os
from pathlib import Path
from flask import Flask, flash, redirect, render_template, session, url_for
from flask_login import current_user, logout_user
from dotenv import load_dotenv
from config import CONFIGS
from .extensions import csrf, db, limiter, login_manager


def create_app(config_name=None, test_config=None):
    load_dotenv()
    app = Flask(__name__, instance_relative_config=True)
    name = config_name or os.getenv("FLASK_ENV", "development")
    app.config.from_object(CONFIGS.get(name, CONFIGS["development"]))
    if test_config:
        app.config.update(test_config)
    if not app.config.get("SECRET_KEY"):
        raise RuntimeError("SECRET_KEY must be provided through the environment.")
    if not app.config.get("ENCRYPTION_KEY"):
        raise RuntimeError("ENCRYPTION_KEY must be provided through the environment.")

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)
    db.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Please sign in to continue."
    login_manager.login_message_category = "warning"

    @app.before_request
    def revoke_deactivated_sessions():
        if current_user.is_authenticated and not current_user.is_active:
            logout_user()
            session.clear()
            flash("This account is inactive.", "danger")
            return redirect(url_for("main.home"))

    @app.after_request
    def add_security_headers(response):
        response.headers.setdefault("Content-Security-Policy", "default-src 'self'; img-src 'self'; style-src 'self'; script-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'")
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        if app.config.get("SESSION_COOKIE_SECURE"):
            response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
        return response

    from .models import User
    @login_manager.user_loader
    def load_user(user_id):
        try:
            return db.session.get(User, int(user_id))
        except (TypeError, ValueError):
            return None

    from .routes import admin, auth, cart, main, orders
    for blueprint in (main.bp, auth.bp, cart.bp, orders.bp, admin.bp):
        app.register_blueprint(blueprint)

    @app.context_processor
    def inject_cart_count():
        from flask_login import current_user
        count = 0
        if current_user.is_authenticated and current_user.cart:
            count = sum(item.quantity for item in current_user.cart.items)
        return {"cart_count": count}

    for status in (400, 401, 403, 404, 429):
        app.register_error_handler(status, lambda error, s=status: (render_template("errors/error.html", code=s), s))
    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return render_template("errors/error.html", code=500), 500
    return app
