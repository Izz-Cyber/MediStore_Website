from pathlib import Path
import secrets
from cryptography.fernet import Fernet

target = Path(__file__).resolve().parents[1] / ".env"
if target.exists():
    raise SystemExit(".env already exists; refusing to overwrite it.")
target.write_text(
    "SECRET_KEY=" + secrets.token_urlsafe(48) + "\n"
    "ENCRYPTION_KEY=" + Fernet.generate_key().decode() + "\n"
    "DATABASE_URL=sqlite:///medistore.db\n"
    "FLASK_ENV=development\n"
    "SESSION_COOKIE_SECURE=false\n",
    encoding="utf-8",
)
print("Created .env with unique local secrets.")
