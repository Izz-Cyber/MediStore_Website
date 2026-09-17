from datetime import date
from decimal import Decimal
from flask import Blueprint, flash, redirect, render_template, url_for
from flask_login import current_user, login_required
from sqlalchemy.exc import SQLAlchemyError
from ..extensions import db
from ..forms import CartQuantityForm, CheckoutForm, EmptyForm
from ..models import Cart, CartItem, Order, OrderItem, Product
from ..security.encryption import encrypt_text

bp = Blueprint("cart", __name__, url_prefix="/cart")


def _cart():
    if not current_user.cart:
        current_user.cart = Cart()
        db.session.commit()
    return current_user.cart


@bp.get("")
@login_required
def view():
    return render_template("cart/view.html", cart=_cart(), update_form=CartQuantityForm(), empty_form=EmptyForm())


@bp.post("/add/<int:product_id>")
@login_required
def add(product_id):
    form = CartQuantityForm()
    if not form.validate_on_submit():
        flash("Choose a valid quantity.", "danger")
        return redirect(url_for("main.product_detail", product_id=product_id))
    product = db.get_or_404(Product, product_id)
    if product.expiry_date <= __import__("datetime").date.today() or product.quantity < form.quantity.data:
        flash("The requested quantity is not available.", "danger")
        return redirect(url_for("main.product_detail", product_id=product.id))
    cart = _cart()
    item = db.session.scalar(db.select(CartItem).where(CartItem.cart_id == cart.id, CartItem.product_id == product.id))
    requested = form.quantity.data + (item.quantity if item else 0)
    if requested > product.quantity:
        flash("The requested quantity exceeds available stock.", "danger")
    else:
        if item:
            item.quantity = requested
        else:
            db.session.add(CartItem(cart=cart, product=product, quantity=requested))
        db.session.commit()
        flash("Product added to your cart.", "success")
    return redirect(url_for("cart.view"))


@bp.post("/update/<int:item_id>")
@login_required
def update(item_id):
    item = db.get_or_404(CartItem, item_id)
    if item.cart.user_id != current_user.id:
        return ("", 403)
    form = CartQuantityForm()
    if form.validate_on_submit() and form.quantity.data <= item.product.quantity:
        item.quantity = form.quantity.data
        db.session.commit()
        flash("Cart updated.", "success")
    else:
        flash("Invalid quantity or insufficient stock.", "danger")
    return redirect(url_for("cart.view"))


@bp.post("/remove/<int:item_id>")
@login_required
def remove(item_id):
    form = EmptyForm()
    item = db.get_or_404(CartItem, item_id)
    if item.cart.user_id != current_user.id:
        return ("", 403)
    if form.validate_on_submit():
        db.session.delete(item)
        db.session.commit()
        flash("Item removed.", "info")
    return redirect(url_for("cart.view"))


@bp.route("/checkout", methods=["GET", "POST"])
@login_required
def checkout():
    cart = _cart()
    form = CheckoutForm()
    if not cart.items:
        flash("Your cart is empty.", "warning")
        return redirect(url_for("cart.view"))
    if form.validate_on_submit():
        try:
            total = Decimal("0.00")
            order = Order(user=current_user, total_amount=0, shipping_address_encrypted=encrypt_text(form.shipping_address.data.strip()))
            db.session.add(order)
            for cart_item in list(cart.items):
                product = cart_item.product
                result = db.session.execute(
                    db.update(Product)
                    .where(Product.id == cart_item.product_id, Product.quantity >= cart_item.quantity, Product.expiry_date > date.today())
                    .values(quantity=Product.quantity - cart_item.quantity)
                )
                if result.rowcount != 1:
                    raise ValueError(f"Insufficient stock for {cart_item.product.name}.")
                line_price = product.price
                total += line_price * cart_item.quantity
                order.items.append(OrderItem(product=product, quantity=cart_item.quantity, price=line_price))
                db.session.delete(cart_item)
            order.total_amount = total
            db.session.commit()
            flash("Your order was placed successfully.", "success")
            return redirect(url_for("orders.detail", order_id=order.id))
        except (ValueError, SQLAlchemyError) as exc:
            db.session.rollback()
            message = str(exc) if isinstance(exc, ValueError) else "Checkout could not be completed. No charges were made."
            flash(message, "danger")
    return render_template("cart/checkout.html", cart=cart, form=form)
