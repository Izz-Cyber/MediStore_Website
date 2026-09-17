from datetime import date
from flask import Blueprint, flash, redirect, render_template, url_for
from sqlalchemy.exc import IntegrityError
from ..extensions import db
from ..forms import CategoryForm, EmptyForm, ProductForm, StatusForm
from ..models import Category, Order, Product, User
from ..security.authorization import admin_required
from ..security.uploads import save_image

bp = Blueprint("admin", __name__, url_prefix="/admin")


def _category_choices(form):
    form.category_id.choices = [(c.id, c.name) for c in db.session.scalars(db.select(Category).order_by(Category.name)).all()]


@bp.get("")
@admin_required
def dashboard():
    stats = {"users": db.session.scalar(db.select(db.func.count(User.id))), "products": db.session.scalar(db.select(db.func.count(Product.id))), "orders": db.session.scalar(db.select(db.func.count(Order.id))), "revenue": db.session.scalar(db.select(db.func.coalesce(db.func.sum(Order.total_amount), 0)).where(Order.status != "cancelled"))}
    recent = db.session.scalars(db.select(Order).order_by(Order.created_at.desc()).limit(5)).all()
    return render_template("admin/dashboard.html", stats=stats, recent=recent)


@bp.get("/products")
@admin_required
def products():
    return render_template("admin/products.html", products=db.session.scalars(db.select(Product).order_by(Product.name)).all(), delete_form=EmptyForm())


@bp.route("/products/new", methods=["GET", "POST"])
@admin_required
def product_new():
    form = ProductForm(); _category_choices(form)
    if form.validate_on_submit():
        try:
            image = save_image(form.image.data)
            product = Product(name=form.name.data.strip(), description=form.description.data.strip(), price=form.price.data, quantity=form.quantity.data, category_id=form.category_id.data, manufacturer=form.manufacturer.data.strip(), expiry_date=form.expiry_date.data, image=image)
            db.session.add(product); db.session.commit(); flash("Product created.", "success")
            return redirect(url_for("admin.products"))
        except ValueError as exc:
            flash(str(exc), "danger")
    return render_template("admin/product_form.html", form=form, title="Add product")


@bp.route("/products/<int:product_id>/edit", methods=["GET", "POST"])
@admin_required
def product_edit(product_id):
    product = db.get_or_404(Product, product_id)
    form = ProductForm(obj=product); _category_choices(form)
    if form.validate_on_submit():
        try:
            image = save_image(form.image.data)
            for field in ("name", "description", "price", "quantity", "category_id", "manufacturer", "expiry_date"):
                setattr(product, field, getattr(form, field).data.strip() if field in {"name", "description", "manufacturer"} else getattr(form, field).data)
            if image: product.image = image
            db.session.commit(); flash("Product updated.", "success")
            return redirect(url_for("admin.products"))
        except ValueError as exc: flash(str(exc), "danger")
    return render_template("admin/product_form.html", form=form, title="Edit product", product=product)


@bp.post("/products/<int:product_id>/delete")
@admin_required
def product_delete(product_id):
    form = EmptyForm(); product = db.get_or_404(Product, product_id)
    if form.validate_on_submit():
        try: db.session.delete(product); db.session.commit(); flash("Product deleted.", "info")
        except IntegrityError: db.session.rollback(); flash("Products in order history cannot be deleted.", "danger")
    return redirect(url_for("admin.products"))


@bp.route("/categories", methods=["GET", "POST"])
@admin_required
def categories():
    form = CategoryForm()
    if form.validate_on_submit():
        existing = db.session.scalar(db.select(Category).where(Category.name.ilike(form.name.data.strip())))
        if existing: flash("Category already exists.", "danger")
        else: db.session.add(Category(name=form.name.data.strip(), description=form.description.data.strip())); db.session.commit(); flash("Category created.", "success"); return redirect(url_for("admin.categories"))
    return render_template("admin/categories.html", categories=db.session.scalars(db.select(Category).order_by(Category.name)).all(), form=form, delete_form=EmptyForm())


@bp.post("/categories/<int:category_id>/delete")
@admin_required
def category_delete(category_id):
    form = EmptyForm(); category = db.get_or_404(Category, category_id)
    if form.validate_on_submit():
        if category.products.count(): flash("Move or delete products in this category first.", "danger")
        else: db.session.delete(category); db.session.commit(); flash("Category deleted.", "info")
    return redirect(url_for("admin.categories"))


@bp.route("/categories/<int:category_id>/edit", methods=["GET", "POST"])
@admin_required
def category_edit(category_id):
    category = db.get_or_404(Category, category_id)
    form = CategoryForm(obj=category)
    if form.validate_on_submit():
        duplicate = db.session.scalar(db.select(Category).where(Category.id != category.id, Category.name.ilike(form.name.data.strip())))
        if duplicate:
            flash("Category already exists.", "danger")
        else:
            category.name = form.name.data.strip()
            category.description = form.description.data.strip()
            db.session.commit()
            flash("Category updated.", "success")
            return redirect(url_for("admin.categories"))
    return render_template("admin/category_form.html", form=form, category=category)


@bp.get("/users")
@admin_required
def users():
    return render_template("admin/users.html", users=db.session.scalars(db.select(User).order_by(User.created_at.desc())).all(), action_form=EmptyForm())


@bp.post("/users/<int:user_id>/toggle")
@admin_required
def user_toggle(user_id):
    from flask_login import current_user
    form = EmptyForm(); user = db.get_or_404(User, user_id)
    if form.validate_on_submit():
        if user.id == current_user.id: flash("You cannot deactivate your own account.", "danger")
        else: user.is_active = not user.is_active; user.failed_login_attempts = 0; user.locked_until = None; db.session.commit(); flash("User status updated.", "success")
    return redirect(url_for("admin.users"))


@bp.post("/users/<int:user_id>/unlock")
@admin_required
def user_unlock(user_id):
    form = EmptyForm(); user = db.get_or_404(User, user_id)
    if form.validate_on_submit():
        user.failed_login_attempts = 0
        user.locked_until = None
        db.session.commit()
        flash("Account lock cleared.", "success")
    return redirect(url_for("admin.users"))


@bp.get("/orders")
@admin_required
def orders():
    return render_template("admin/orders.html", orders=db.session.scalars(db.select(Order).order_by(Order.created_at.desc())).all())


@bp.route("/orders/<int:order_id>", methods=["GET", "POST"])
@admin_required
def order_detail(order_id):
    order = db.get_or_404(Order, order_id); form = StatusForm(obj=order)
    if form.validate_on_submit(): order.status = form.status.data; db.session.commit(); flash("Order status updated.", "success"); return redirect(url_for("admin.order_detail", order_id=order.id))
    return render_template("admin/order_detail.html", order=order, form=form)
