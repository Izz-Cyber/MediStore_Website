from datetime import date, timedelta
from io import BytesIO
from app.extensions import db
from app.models import Category, Product
from app.security.uploads import save_image
from .conftest import login


def _product_data(name="Test Product"):
    return {"name":name,"description":"A sufficiently descriptive safe test product.","price":"12.50","quantity":"4","category_id":"1","manufacturer":"Test Maker","expiry_date":str(date.today()+timedelta(days=365))}


def test_product_crud(app, client):
    login(client, "admin")
    response=client.post("/admin/products/new",data=_product_data(),follow_redirects=True)
    assert b"Product created" in response.data
    with app.app_context(): product=db.session.scalar(db.select(Product).where(Product.name=="Test Product")); product_id=product.id
    data=_product_data("Updated Product")
    assert b"Product updated" in client.post(f"/admin/products/{product_id}/edit",data=data,follow_redirects=True).data
    assert b"Product deleted" in client.post(f"/admin/products/{product_id}/delete",follow_redirects=True).data
    with app.app_context(): assert db.session.get(Product,product_id) is None


def test_stored_xss_is_escaped(app, client):
    login(client, "admin")
    payload="<script>alert(1)</script>"
    client.post("/admin/products/new",data=_product_data(payload))
    response=client.get("/products")
    assert payload.encode() not in response.data
    assert b"&lt;script&gt;alert(1)&lt;/script&gt;" in response.data


def test_path_traversal_upload_rejected(app):
    from werkzeug.datastructures import FileStorage
    with app.app_context():
        malicious=FileStorage(stream=BytesIO(b"not-an-image"),filename="../../secret.png",content_type="image/png")
        try: save_image(malicious)
        except ValueError: pass
        else: raise AssertionError("Traversal upload was accepted")


def test_category_create_update_delete(app,client):
    login(client,"admin")
    client.post("/admin/categories",data={"name":"Wellness","description":"Wellness category"})
    with app.app_context(): category=db.session.scalar(db.select(Category).where(Category.name=="Wellness")); cid=category.id
    client.post(f"/admin/categories/{cid}/edit",data={"name":"Daily Wellness","description":"Updated"})
    client.post(f"/admin/categories/{cid}/delete")
    with app.app_context(): assert db.session.get(Category,cid) is None
