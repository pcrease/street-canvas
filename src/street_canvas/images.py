"""Reading and writing the large images this project works with."""

from io import BytesIO
from pathlib import Path
from typing import Any

from PIL import Image, UnidentifiedImageError

from street_canvas.errors import StreetCanvasError

# Poster-sized maps exceed Pillow's "decompression bomb" limit. Every image
# opened here is one the user made or chose, so the limit does not apply.
Image.MAX_IMAGE_PIXELS = None

# Pillow would otherwise try every format it knows, whatever the file is called. Some,
# such as EPS, run other programs.
INPUT_FORMATS = ("PNG", "JPEG", "TIFF", "WEBP")


def open_image(source: Path | BytesIO) -> Image.Image:
    """Load a PNG, JPEG, TIFF or WebP image, reporting unreadable files clearly."""
    name = source if isinstance(source, Path) else "the image from Modal"
    try:
        with Image.open(source, formats=INPUT_FORMATS) as image:
            image.load()
            return image.copy()
    except UnidentifiedImageError as error:
        raise StreetCanvasError(
            f"Cannot read {name}. It must be a PNG, JPEG, TIFF or WebP image."
        ) from error
    except OSError as error:
        raise StreetCanvasError(f"Cannot read {name}: {error}") from error


def save_image(image: Image.Image, path: Path, dpi: int | None = None) -> None:
    """Save an image, creating parent folders, in the format given by the file extension."""
    path.parent.mkdir(parents=True, exist_ok=True)
    options: dict[str, Any] = {"dpi": (dpi, dpi)} if dpi is not None else {}
    try:
        image.save(path, **options)
    except (OSError, ValueError) as error:
        raise StreetCanvasError(f"Cannot write image {path}: {error}") from error
