# MediStore — Secure Medicine E-Commerce

MediStore is a complete Flask/SQLite academic application for browsing healthcare products, maintaining a cart, performing transactional checkout, viewing owner-scoped orders, and administering products, categories, users, and orders. It deliberately provides no diagnosis or medical advice.

## Features

- Registration, secure login/logout, scrypt password hashing, database account lockout, and rate limiting
- Searchable/filterable database catalogue with product details and image uploads
- Persistent one-per-user cart, stock-aware quantity management, and atomic checkout
- Encrypted delivery addresses, customer order history, and IDOR-safe order details
- Admin dashboard and CRUD for products/categories, account activation, and order status workflow
- CSRF protection, server validation, ORM queries, secure upload handling, safe templates, hardened sessions, and secure error pages
- Responsive HTML/CSS interface with small, progressive Vanilla JavaScript enhancements

## Technology

Python 3.11+, Flask 3, Flask-SQLAlchemy / SQLAlchemy 2, SQLite, Flask-Login, Flask-WTF, Flask-Limiter, Werkzeug, `cryptography` Fernet, HTML5, CSS3, and Vanilla JavaScript.

## Architecture

```text
app/
├── models/       User, catalogue, cart, and order persistence
├── routes/       Public, auth, cart, order, and admin blueprints
├── security/     RBAC, Fernet encryption, and upload validation
├── templates/    Jinja pages grouped by business area
└── static/       Responsive CSS, progressive JS, and uploads
tests/            Functional and adversarial pytest suite
config.py         Environment-specific secure settings
run.py            Development entry point
seed.py           Idempotent database seed
docs/SECURITY.md  Requirements, STRIDE, DREAD, SSDLC, and audit
```

The application-factory pattern in `app/__init__.py` constructs isolated development, test, and production instances. Blueprints own routes, model modules own persistence, forms own validation, and the `security` package holds auditable controls.

## Installation

From the project directory:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python scripts/generate_env.py
python seed.py
python run.py
```

Open `http://127.0.0.1:5000`. The generator refuses to overwrite an existing `.env`.

For Bash-like shells, activate with `source .venv/bin/activate`; the remaining commands are unchanged.

## Environment variables

Copying `.env.example` manually is supported, but generate unique values. Required values are:

- `SECRET_KEY`: at least 32 random bytes for sessions and CSRF
- `ENCRYPTION_KEY`: URL-safe Fernet key; generate with `Fernet.generate_key()`
- `DATABASE_URL`: `sqlite:///medistore.db` places the local database in Flask's protected instance directory
- `FLASK_ENV`: `development`, `testing`, or `production`
- `SESSION_COOKIE_SECURE`: `true` behind production HTTPS
- `RATELIMIT_STORAGE_URI`: use shared Redis-compatible storage for multi-worker production

Startup fails closed if either required secret is absent. `.env` and database files are ignored by Git.

## Database and seed data

`python seed.py` creates the real schema using SQLAlchemy and idempotently loads four categories, six products, and two development users:

| Role | Username | Password |
|---|---|---|
| Admin | `admin` | `ChangeThisPassword123!` |
| Customer | `customer` | `ChangeThisPassword123!` |

These passwords are hashed with scrypt but are public development credentials. Change or remove both accounts before any deployment. Re-running the seed does not duplicate records.

## Running tests

```powershell
python -m pytest -q
```

Tests use an isolated in-memory SQLite database. They cover successful and failed authentication, lockout, logout, RBAC, CSRF rejection, SQL injection payloads, XSS output encoding, IDOR, traversal uploads, product/category CRUD, encrypted address recovery, checkout success, inventory updates, and transaction rollback.

## Security model

- **RBAC:** `admin_required` performs a server-side role check. Customers receive 403 for every admin blueprint route.
- **Resource authorization:** order detail fetches the record and validates owner or admin role; cart mutations validate the cart owner.
- **Authentication:** Werkzeug scrypt hashes; generic failures; three-attempt, 15-minute database lockout; IP endpoint rate limits; session clearing before login and on logout.
- **Database:** ORM-only operations; escaped search wildcards; foreign keys and uniqueness constraints; all checkout changes commit together or roll back together.
- **Web controls:** global CSRF middleware; Jinja autoescaping; no unsafe filters; strict WTForms ranges/formats; secure image names plus signature checks; 2 MB request limit.
- **Confidentiality:** shipping addresses use Fernet authenticated encryption; its key remains outside source control.

The complete security requirements, abuse cases, STRIDE/DREAD models, SSDLC, and implementation audit are in [docs/SECURITY.md](docs/SECURITY.md).

## Production deployment notes

Use a production WSGI server behind HTTPS; set `FLASK_ENV=production`, a new `SECRET_KEY`, a protected/persistently backed `ENCRYPTION_KEY`, `SESSION_COOKIE_SECURE=true`, and shared rate-limit storage. Disable development accounts, restrict `.env` and database filesystem permissions, configure reverse-proxy trusted headers deliberately, centralize structured logs without secrets, automate encrypted backups, test restores, and run dependency/vulnerability scanning. Debug mode is explicitly disabled in all supplied configurations.

For schema evolution beyond this academic version, introduce Flask-Migrate/Alembic rather than deleting the SQLite database. Back up both the database and the Fernet key: losing the latter makes saved addresses unrecoverable.
