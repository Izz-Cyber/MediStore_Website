from decimal import Decimal
from app.extensions import db
from app.models import CartItem, Order, OrderItem, Product, User
from app.security.encryption import encrypt_text
from .conftest import login


def test_cart_checkout_real_transaction(app, client):
    login(client)
    client.post("/cart/add/1", data={"quantity":2})
    response = client.post("/cart/checkout", data={"shipping_address":"10 Test Street, Test City"}, follow_redirects=True)
    assert b"order was placed" in response.data
    with app.app_context():
        order = db.session.scalar(db.select(Order))
        assert order.total_amount == Decimal("11.00")
        assert len(order.items) == 1 and order.shipping_address == "10 Test Street, Test City"
        assert db.session.get(Product, 1).quantity == 8


def test_checkout_rolls_back_on_insufficient_stock(app, client):
    login(client)
    with app.app_context():
        user = db.session.scalar(db.select(User).where(User.username=="customer"))
        db.session.add(CartItem(cart=user.cart, product_id=1, quantity=11)); db.session.commit()
    response = client.post("/cart/checkout", data={"shipping_address":"10 Test Street, Test City"}, follow_redirects=True)
    assert b"Insufficient stock" in response.data
    with app.app_context():
        assert db.session.scalar(db.select(db.func.count(Order.id))) == 0
        assert db.session.get(Product, 1).quantity == 10
        assert db.session.scalar(db.select(db.func.count(CartItem.id))) == 1


def test_idor_blocks_another_customers_order(app, client):
    with app.app_context():
        other = db.session.scalar(db.select(User).where(User.username=="other"))
        order = Order(user=other, total_amount=5, shipping_address_encrypted=encrypt_text("Other private address"))
        order.items.append(OrderItem(product_id=1, quantity=1, price=5))
        db.session.add(order); db.session.commit(); order_id=order.id
    login(client)
    assert client.get(f"/orders/{order_id}").status_code == 403
