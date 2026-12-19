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


# ---------------------------------------------------------------------------------------------------------------
# The Pennywise logo (v2.1.3): one file per theme in assets/logo/. The files are square canvases with a solid
# background and a lot of empty margin, so the helpers below trim the margin (in memory; the files are never changed)
# and scale the result for the place it is shown. Both return None if a file is missing, so the page can fall back to text.
# ---------------------------------------------------------------------------------------------------------------
LOGO_DIR = Path(__file__).resolve().parent.parent / "assets" / "logo"
LOGO_FILES = {"dark": "pennywise-logo-dark.png", "light": "pennywise-logo-light.png"}


def _trimmed_logo(theme: str):
    """The logo for `theme` ("dark" or "light") as a PIL image with the empty margin trimmed (a small margin is kept)."""
    import numpy as np
    from PIL import Image

    with Image.open(LOGO_DIR / LOGO_FILES[theme]) as img:
        rgb = img.convert("RGB")
    a = np.asarray(rgb).astype(int)
    corners = np.array([a[0, 0], a[0, -1], a[-1, 0], a[-1, -1]])
    background = np.median(corners, axis=0)
    ys, xs = np.where(np.abs(a - background).sum(axis=2) > 40)          # anything clearly different from the background
    if len(xs) == 0:
        return rgb
    pad = int(0.04 * max(xs.max() - xs.min(), ys.max() - ys.min()))
    box = (max(xs.min() - pad, 0), max(ys.min() - pad, 0), min(xs.max() + pad + 1, rgb.width), min(ys.max() + pad + 1, rgb.height))
    return rgb.crop(box)


@lru_cache(maxsize=16)
def logo_data_uri(theme: str, height: int) -> tuple[str, float] | None:
    """(PNG data URI, width / height) of the trimmed logo, drawn 3 times as tall as `height` so it stays sharp on
    high-resolution screens (the page shows it `height` pixels tall). None if the file is missing or unreadable."""
    try:
        from PIL import Image
        logo = _trimmed_logo(theme)
        aspect = logo.width / logo.height
        logo = logo.resize((round(3 * height * aspect), 3 * height), Image.LANCZOS)
        buf = io.BytesIO()
        logo.save(buf, "PNG", optimize=True)
    except Exception:
        return None
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode(), aspect


@lru_cache(maxsize=4)
def logo_icon(theme: str, size: int = 128):
    """A square tab icon (PIL image) of the emblem at the top of the logo (the cap, coin and arrow, without the wordmark),
    cropped tight and centred on the logo's own background colour so it stays recognisable at 16 px. The dark logo gives the
    dark icon and the light logo the light icon. None if the file is missing or unreadable."""
    try:
        import numpy as np
        from PIL import Image
        logo = _trimmed_logo(theme)
        a = np.asarray(logo).astype(int)
        background = np.median(np.array([a[0, 0], a[0, -1], a[-1, 0], a[-1, -1]]), axis=0)
        top = logo.crop((0, 0, logo.width, round(0.62 * logo.height)))       # above the wordmark
        ys, xs = np.where(np.abs(np.asarray(top).astype(int) - background).sum(axis=2) > 40)
        emblem = top.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
        side = round(max(emblem.size) * 1.2)                                  # 10% of breathing room on every side
        canvas = Image.new("RGB", (side, side), tuple(int(v) for v in background))
        canvas.paste(emblem, ((side - emblem.width) // 2, (side - emblem.height) // 2))
        return canvas.resize((size, size), Image.LANCZOS)
    except Exception:
        return None
