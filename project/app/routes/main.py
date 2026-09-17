from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import or_
from ..extensions import db
from ..forms import ProfileForm
from ..models import Category, Product, User

bp = Blueprint("main", __name__)


@bp.get("/")
def home():
    products = db.session.scalars(db.select(Product).where(Product.quantity > 0).order_by(Product.created_at.desc()).limit(8)).all()
    categories = db.session.scalars(db.select(Category).order_by(Category.name).limit(6)).all()
    return render_template("home.html", products=products, categories=categories)


@bp.get("/products")
def products():
    query = request.args.get("q", "").strip()[:100]
    category_id = request.args.get("category", type=int)
    stmt = db.select(Product).order_by(Product.name)
    if query:
        escaped = query.replace("%", r"\%").replace("_", r"\_")
        term = f"%{escaped}%"
        stmt = stmt.where(or_(Product.name.ilike(term, escape="\\"), Product.description.ilike(term, escape="\\"), Product.manufacturer.ilike(term, escape="\\")))
    if category_id:
        stmt = stmt.where(Product.category_id == category_id)
    products = db.session.scalars(stmt).all()
    categories = db.session.scalars(db.select(Category).order_by(Category.name)).all()
    return render_template("products/list.html", products=products, categories=categories, query=query, selected_category=category_id)


@bp.get("/products/<int:product_id>")
def product_detail(product_id):
    product = db.get_or_404(Product, product_id)
    return render_template("products/detail.html", product=product)


@bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    form = ProfileForm(obj=current_user)
    if form.validate_on_submit():
        username, email = form.username.data.strip(), form.email.data.strip().lower()
        duplicate = db.session.scalar(db.select(User).where(User.id != current_user.id, or_(User.username.ilike(username), User.email.ilike(email))))
        if duplicate:
            flash("Those profile details are already in use.", "danger")
        else:
            current_user.username, current_user.email = username, email
            db.session.commit()
            flash("Profile updated.", "success")
            return redirect(url_for("main.profile"))
    return render_template("profile.html", form=form)
