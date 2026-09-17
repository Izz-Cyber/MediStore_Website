from flask import Blueprint, abort, render_template
from flask_login import current_user, login_required
from ..extensions import db
from ..models import Order

bp = Blueprint("orders", __name__, url_prefix="/orders")


@bp.get("")
@login_required
def list_orders():
    stmt = db.select(Order).where(Order.user_id == current_user.id).order_by(Order.created_at.desc())
    return render_template("orders/list.html", orders=db.session.scalars(stmt).all())


@bp.get("/<int:order_id>")
@login_required
def detail(order_id):
    order = db.get_or_404(Order, order_id)
    if order.user_id != current_user.id and not current_user.is_admin:
        abort(403)
    return render_template("orders/detail.html", order=order)
