import uuid
from pathlib import Path
from flask import current_app
from werkzeug.utils import secure_filename

ALLOWED_SIGNATURES = {b"\x89PNG": ".png", b"\xff\xd8\xff": ".jpg", b"GIF8": ".gif"}


def save_image(file_storage):
    if not file_storage or not file_storage.filename:
        return None
    original = secure_filename(file_storage.filename)
    suffix = Path(original).suffix.lower()
    if suffix not in {".png", ".jpg", ".jpeg", ".gif", ".webp"} or ".." in file_storage.filename:
        raise ValueError("Only PNG, JPEG, GIF, or WebP images are allowed.")
    header = file_storage.stream.read(12)
    file_storage.stream.seek(0)
    detected = ".webp" if header.startswith(b"RIFF") and header[8:12] == b"WEBP" else next((ext for sig, ext in ALLOWED_SIGNATURES.items() if header.startswith(sig)), None)
    if not detected or (detected == ".jpg" and suffix not in {".jpg", ".jpeg"}) or (detected != ".jpg" and detected != suffix):
        raise ValueError("The uploaded file content is not a valid image.")
    filename = f"{uuid.uuid4().hex}{suffix}"
    upload_dir = Path(current_app.config["UPLOAD_FOLDER"]).resolve()
    target = (upload_dir / filename).resolve()
    if target.parent != upload_dir:
        raise ValueError("Invalid upload path.")
    file_storage.save(target)
    return filename
