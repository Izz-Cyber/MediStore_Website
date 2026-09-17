from datetime import datetime, timedelta, timezone
from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_user, logout_user
from sqlalchemy import or_
from werkzeug.security import check_password_hash, generate_password_hash
from ..extensions import db, limiter
from ..forms import LoginForm, RegisterForm
from ..models import Cart, User

bp = Blueprint("auth", __name__, url_prefix="/auth")
_DUMMY_PASSWORD_HASH = generate_password_hash("timing-only-random-noncredential", method="scrypt")


@bp.route("/register", methods=["GET", "POST"])
@limiter.limit("5 per hour")
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.home"))
    form = RegisterForm()
    if form.validate_on_submit():
        username = form.username.data.strip()
        email = form.email.data.strip().lower()
        exists = db.session.scalar(db.select(User).where(or_(User.username.ilike(username), User.email.ilike(email))))
        if exists:
            flash("An account with those details cannot be created.", "danger")
        else:
            user = User(username=username, email=email, role="customer")
            user.set_password(form.password.data)
            user.cart = Cart()
            db.session.add(user)
            db.session.commit()
            flash("Account created. You can now sign in.", "success")
            return redirect(url_for("auth.login"))
    return render_template("auth/register.html", form=form)


@bp.route("/login", methods=["GET", "POST"])
@limiter.limit("10 per minute")
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.home"))
    form = LoginForm()
    if form.validate_on_submit():
        identity = form.identity.data.strip().lower()
        user = db.session.scalar(db.select(User).where(or_(db.func.lower(User.username) == identity, db.func.lower(User.email) == identity)))
        now = datetime.now(timezone.utc)
        locked = bool(user and user.locked_until and user.locked_until.replace(tzinfo=timezone.utc) > now)
        # An unknown identity still performs the expensive hash check, reducing
        # the usefulness of response timing for account enumeration.
        password_ok = user.check_password(form.password.data) if user else check_password_hash(_DUMMY_PASSWORD_HASH, form.password.data)
        valid = bool(user and user.is_active and not locked and password_ok)
        if not valid:
            if user and user.is_active and not locked:
                user.failed_login_attempts += 1
                if user.failed_login_attempts >= 3:
                    user.locked_until = now + timedelta(minutes=15)
                    user.failed_login_attempts = 0
                db.session.commit()
            flash("Invalid username or password.", "danger")
        else:
            user.failed_login_attempts = 0
            user.locked_until = None
            db.session.commit()
            session.clear()
            login_user(user, remember=form.remember.data, fresh=True)
            session.permanent = True
            next_url = request.args.get("next", "")
            if not next_url.startswith("/") or next_url.startswith("//"):
                next_url = url_for("main.home")
            flash(f"Welcome back, {user.username}.", "success")
            return redirect(next_url)
    return render_template("auth/login.html", form=form)


@bp.post("/logout")
def logout():
    if current_user.is_authenticated:
        logout_user()
    session.clear()
    flash("You have been signed out securely.", "info")
    return redirect(url_for("main.home"))
