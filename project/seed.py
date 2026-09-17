from datetime import date, timedelta
from decimal import Decimal
from app import create_app
from app.extensions import db
from app.models import Cart, Category, Product, User

app = create_app()

CATEGORIES = [
    ("Pain Relief", "Everyday products for temporary relief of minor aches."),
    ("First Aid", "Practical supplies for a prepared household kit."),
    ("Vitamins", "Nutritional supplements and daily wellness support."),
    ("Personal Care", "Daily hygiene and personal healthcare essentials."),
]
PRODUCTS = [
    ("Paracetamol 500mg", "Tablets for temporary relief of mild pain and fever. Read and follow the label.", "Pain Relief", "4.99", 80, "Carewell Labs", 730),
    ("Digital Thermometer", "Fast digital temperature measurement with a clear display and protective case.", "First Aid", "12.50", 32, "HealthSense", 1825),
    ("Adhesive Bandages", "Flexible assorted-size sterile adhesive bandages in a 40-piece pack.", "First Aid", "6.75", 45, "SafeAid", 1095),
    ("Vitamin C 500mg", "A 60-tablet dietary supplement for routine nutritional support.", "Vitamins", "9.90", 55, "VitaCore", 540),
    ("Hand Sanitizer", "70% alcohol hand sanitizer gel in a convenient 250 ml bottle.", "Personal Care", "5.25", 70, "PureGuard", 720),
    ("Reusable Cold Pack", "Flexible reusable hot and cold compress for household first-aid use.", "First Aid", "8.40", 25, "SafeAid", 1825),
]

with app.app_context():
    db.create_all()
    by_name = {}
    for name, description in CATEGORIES:
        category = db.session.scalar(db.select(Category).where(Category.name == name))
        if not category:
            category = Category(name=name, description=description)
            db.session.add(category)
        by_name[name] = category
    db.session.flush()
    for username, email, role in (("admin", "admin@medistore.local", "admin"), ("customer", "customer@medistore.local", "customer")):
        if not db.session.scalar(db.select(User).where(User.username == username)):
            user = User(username=username, email=email, role=role, cart=Cart())
            user.set_password("ChangeThisPassword123!")
            db.session.add(user)
    for name, description, category, price, quantity, manufacturer, days in PRODUCTS:
        if not db.session.scalar(db.select(Product).where(Product.name == name)):
            db.session.add(Product(name=name, description=description, category=by_name[category], price=Decimal(price), quantity=quantity, manufacturer=manufacturer, expiry_date=date.today() + timedelta(days=days)))
    db.session.commit()
    print("Seed complete. Change all development passwords before production use.")
