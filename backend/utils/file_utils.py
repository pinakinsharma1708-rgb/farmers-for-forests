"""
Generic file helpers: extension checks, safe filenames, session directories.
"""
import os
import re
import uuid

from config import Config


def allowed_file(filename: str) -> bool:
    if "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in Config.ALLOWED_EXTENSIONS


def get_extension(filename: str) -> str:
    if "." not in filename:
        return ""
    return filename.rsplit(".", 1)[1].lower()


def is_pdf(filename: str) -> bool:
    return get_extension(filename) == "pdf"


def is_image(filename: str) -> bool:
    return get_extension(filename) in ("jpg", "jpeg", "png", "webp", "gif")


def safe_filename(filename: str) -> str:
    """Strip path separators and unsafe characters, keep extension."""
    filename = os.path.basename(filename)
    filename = re.sub(r"[^A-Za-z0-9._\-]", "_", filename)
    if not filename:
        filename = f"file_{uuid.uuid4().hex[:8]}"
    return filename


def new_session_id() -> str:
    return str(uuid.uuid4())


def new_file_id() -> str:
    return uuid.uuid4().hex[:12]


def session_dir(session_id: str) -> str:
    path = os.path.join(Config.UPLOAD_FOLDER, session_id)
    os.makedirs(path, exist_ok=True)
    return path


def session_meta_path(session_id: str) -> str:
    return os.path.join(session_dir(session_id), "meta.json")


def session_result_path(session_id: str) -> str:
    return os.path.join(session_dir(session_id), "result.json")


def human_size(num_bytes: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if num_bytes < 1024:
            return f"{num_bytes:.1f}{unit}"
        num_bytes /= 1024
    return f"{num_bytes:.1f}TB"
