from cryptography.fernet import Fernet
from app import create_app
from app.extensions import db
from app.models import User
from .conftest import login


def test_correct_login_and_logout(client):
    response = login(client)
    assert response.status_code == 200 and b"Welcome back" in response.data
    response = client.post("/auth/logout", follow_redirects=True)
    assert b"signed out securely" in response.data


def test_wrong_password_and_generic_message(client):
    response = login(client, "does-not-exist", "BadPassword!")
    assert b"Invalid username or password" in response.data
    assert b"Username does not exist" not in response.data


def test_account_locks_after_three_failures(app, client):
    for _ in range(3): login(client, password="WrongPassword123!")
    with app.app_context():
        user = db.session.scalar(db.select(User).where(User.username == "customer"))
        assert user.locked_until is not None
    response = login(client)
    assert b"Invalid username or password" in response.data


def test_customer_cannot_access_admin(client):
    login(client)
    assert client.get("/admin").status_code == 403


def test_csrf_rejects_missing_token(tmp_path):
    app = create_app("testing", {"SECRET_KEY":"csrf-test-secret-long-enough", "ENCRYPTION_KEY":Fernet.generate_key().decode(), "SQLALCHEMY_DATABASE_URI":"sqlite:///:memory:", "WTF_CSRF_ENABLED":True, "UPLOAD_FOLDER":str(tmp_path)})
    with app.app_context(): db.create_all()
    response = app.test_client().post("/auth/register", data={"username":"alice"})
    assert response.status_code == 400


def test_csrf_protected_login_accepts_valid_token(tmp_path):
    app = create_app("testing", {"SECRET_KEY":"csrf-login-test-secret-long-enough", "ENCRYPTION_KEY":Fernet.generate_key().decode(), "SQLALCHEMY_DATABASE_URI":"sqlite:///:memory:", "WTF_CSRF_ENABLED":True, "UPLOAD_FOLDER":str(tmp_path)})
    with app.app_context():
        from app.models import Cart
        db.create_all()
        user = User(username="csrfadmin", email="csrfadmin@test.local", role="admin", cart=Cart())
        user.set_password("StrongPassword123!")
        db.session.add(user)
        db.session.commit()
    client = app.test_client()
    page = client.get("/auth/login")
    html = page.get_data(as_text=True)
    marker = 'name="csrf_token" type="hidden" value="'
    token = html.split(marker, 1)[1].split('"', 1)[0]
    response = client.post("/auth/login", data={"csrf_token":token, "identity":"csrfadmin", "password":"StrongPassword123!"}, follow_redirects=True)
    assert response.status_code == 200
    assert b"Welcome back, csrfadmin" in response.data


def test_sql_injection_payload_is_data(client):
    response = client.post("/auth/login", data={"identity":"' OR 1=1 --", "password":"anything"}, follow_redirects=True)
    assert b"Invalid username or password" in response.data
    assert client.get("/products?q=%27+OR+1%3D1+--").status_code == 200
