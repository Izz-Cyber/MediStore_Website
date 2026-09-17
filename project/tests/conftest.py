from datetime import date, timedelta
from cryptography.fernet import Fernet
import pytest
from app import create_app
from app.extensions import db
from app.models import Cart, Category, Product, User


@pytest.fixture()
def app(tmp_path):
    upload = tmp_path / "uploads"
    app = create_app("testing", {
        "SECRET_KEY": "test-only-session-secret-with-sufficient-length",
        "ENCRYPTION_KEY": Fernet.generate_key().decode(),
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "UPLOAD_FOLDER": str(upload),
        "WTF_CSRF_ENABLED": False,
        "RATELIMIT_ENABLED": False,
    })
    with app.app_context():
        db.create_all()
        category = Category(name="First Aid", description="Test category")
        admin = User(username="admin", email="admin@test.local", role="admin", cart=Cart())
        customer = User(username="customer", email="customer@test.local", role="customer", cart=Cart())
        other = User(username="other", email="other@test.local", role="customer", cart=Cart())
        for user in (admin, customer, other): user.set_password("StrongPassword123!")
        product = Product(name="Sterile Bandages", description="A sterile bandage pack for test purposes.", price=5.50, quantity=10, category=category, manufacturer="Safe Co", expiry_date=date.today()+timedelta(days=365))
        db.session.add_all([category, admin, customer, other, product]); db.session.commit()
    yield app


@pytest.fixture()
def client(app): return app.test_client()


def login(client, identity="customer", password="StrongPassword123!"):
    return client.post("/auth/login", data={"identity": identity, "password": password}, follow_redirects=True)
