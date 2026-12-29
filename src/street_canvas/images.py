"""Reading and writing the large images this project works with."""

from pathlib import Path
from typing import Any

from PIL import Image

from street_canvas.errors import StreetCanvasError

# Poster-sized maps exceed Pillow's "decompression bomb" limit. Every image
# opened here is one the user made or chose, so the limit does not apply.
Image.MAX_IMAGE_PIXELS = None


def open_image(path: Path) -> Image.Image:
    """Load an image fully into memory, reporting unreadable files clearly."""
    try:
        with Image.open(path) as image:
            image.load()
            return image.copy()
    except OSError as error:
        raise StreetCanvasError(f"Cannot read image {path}: {error}") from error


def save_image(image: Image.Image, path: Path, dpi: int | None = None) -> None:
    """Save an image, creating parent folders, in the format given by the file extension."""
    path.parent.mkdir(parents=True, exist_ok=True)
    options: dict[str, Any] = {"dpi": (dpi, dpi)} if dpi is not None else {}
    try:
        image.save(path, **options)
    except (OSError, ValueError) as error:
        raise StreetCanvasError(f"Cannot write image {path}: {error}") from error
