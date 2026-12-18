"""
Photo helper for the Home page cards.

The source photos are about 1.7 MB each. Sending them whole on every page load would be slow, so each one
is shrunk once (cached) to a small JPEG and embedded as a data URI. If a file is missing or unreadable we
return None and the page shows a flat block instead, so a missing image never crashes the app.
"""

import base64
import io
from functools import lru_cache
from pathlib import Path

IMAGES_DIR = Path(__file__).resolve().parent.parent / "assets" / "images"


@lru_cache(maxsize=32)
def photo_data_uri(name: str, width: int = 760) -> str | None:
    """Return a small JPEG data URI for assets/images/<name>, or None if it can't be read."""
    try:
        from PIL import Image
        with Image.open(IMAGES_DIR / name) as img:
            img = img.convert("RGB")
            if img.width > width:
                img = img.resize((width, round(img.height * width / img.width)))
            buf = io.BytesIO()
            img.save(buf, "JPEG", quality=82, optimize=True)
    except Exception:
        return None
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
