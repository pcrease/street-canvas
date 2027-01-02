"""Turn a styled map into a clean, print-ready image."""

from pathlib import Path
from typing import cast

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps
from scipy.ndimage import distance_transform_edt

from street_canvas.errors import StreetCanvasError
from street_canvas.options import PageSize

MM_PER_INCH = 25.4
POINTS_PER_INCH = 72

# Print cannot carry a link, so the credit names the licence and spells out the address.
# See https://osmfoundation.org/wiki/Licence/Attribution_Guidelines
CREDIT = "Map data © OpenStreetMap contributors (ODbL)\nopenstreetmap.org/copyright"
CREDIT_POINTS = 7
CREDIT_COLOUR = (90, 90, 90)

# The caption's measurements are fractions of the image's width, so it looks the same on
# every page size.
CAPTION_HEIGHT = 0.13
CAPTION_MAX_WIDTH = 0.8
TITLE_SIZE = 0.06
TITLE_BASELINE = 0.075
TITLE_ONLY_BASELINE = 0.095
TITLE_COLOUR = (40, 40, 40)
SUBTITLE_SIZE = 0.022
SUBTITLE_BASELINE = 0.115


def remove_background(image: Image.Image) -> Image.Image:
    """Cut the map out with the U2-Net model and place it on white.

    The model is downloaded the first time this runs.
    """
    # Imported here because rembg takes several seconds to load.
    from rembg import new_session, remove

    # Only the mask is used: rembg's own cutout darkens soft edges, which leaves a grey halo.
    mask = cast(Image.Image, remove(image, session=new_session("u2net"), only_mask=True))
    return _paste_on_white(image, mask.convert("L"))


def fade_to_boundary(
    image: Image.Image, boundary_mask: Image.Image, fade: float = 0.05
) -> Image.Image:
    """Fade the image to white outside the place's boundary.

    Args:
        image: The map to fade.
        boundary_mask: The mask made by ``render_map``, white inside the boundary.
        fade: Width of the fade, as a fraction of the image's longest side.
    """
    outside = np.asarray(boundary_mask.convert("L")) < 128
    distance = distance_transform_edt(outside)
    width = max(fade * max(boundary_mask.size), 1.0)
    opacity = np.clip(1 - distance / width, 0, 1) * 255
    alpha = Image.fromarray(opacity.astype(np.uint8)).resize(image.size, Image.Resampling.BICUBIC)
    return _paste_on_white(image, alpha)


def fit_to_page(
    image: Image.Image, page_size: PageSize, dpi: int, *, captioned: bool = False
) -> Image.Image:
    """Scale the image to fill a white page, turning the page to suit the image.

    With ``captioned``, the page is shorter by the space that ``add_caption`` adds,
    so the captioned image is exactly the paper size.
    """
    short, long = (round(side / MM_PER_INCH * dpi) for side in page_size.millimetres)
    width, height = (long, short) if image.width > image.height else (short, long)
    if captioned:
        height -= _caption_height(width, dpi)
    return ImageOps.pad(image, (width, height), method=Image.Resampling.LANCZOS, color="white")


def check_caption(title: str | None, subtitle: str | None) -> None:
    """Report a caption that cannot be drawn."""
    if title is None:
        if subtitle:
            raise StreetCanvasError("--subtitle needs a --title to go under.")
        return
    if not title.strip():
        raise StreetCanvasError("--title is empty. Leave it out for a map without a caption.")

    from matplotlib.ft2font import FT2Font

    font = FT2Font(str(_caption_font()))
    missing = [
        character
        for character in dict.fromkeys(title + (subtitle or ""))
        if not font.get_char_index(ord(character))
    ]
    if missing:
        raise StreetCanvasError(
            f"The caption font has no {', '.join(map(repr, missing))}. "
            "Try the name in another alphabet."
        )


def add_caption(image: Image.Image, title: str, subtitle: str | None, dpi: int) -> Image.Image:
    """Extend the image downwards and write a centred title and subtitle there.

    Space is left below the text for ``add_credit``.
    """
    top, width = image.height, image.width
    result = ImageOps.expand(_drawable(image), (0, 0, 0, _caption_height(width, dpi)), fill="white")
    draw = ImageDraw.Draw(result)
    path = _caption_font()

    def write(text: str, size: float, baseline: float, colour: tuple[int, int, int]) -> None:
        font = ImageFont.truetype(path, max(size * width, 1))
        too_wide = font.getlength(text) / (CAPTION_MAX_WIDTH * width)
        if too_wide > 1:
            font = ImageFont.truetype(path, max(size * width / too_wide, 1))
        draw.text((width / 2, top + baseline * width), text, font=font, anchor="ms", fill=colour)

    write(title, TITLE_SIZE, TITLE_BASELINE if subtitle else TITLE_ONLY_BASELINE, TITLE_COLOUR)
    if subtitle:
        write(subtitle, SUBTITLE_SIZE, SUBTITLE_BASELINE, CREDIT_COLOUR)
    return result


def add_credit(image: Image.Image, dpi: int) -> Image.Image:
    """Write the OpenStreetMap credit in the bottom right corner.

    The text has the same printed size on every page, and only shrinks if the
    image is too narrow for it. A white box keeps it readable on top of a map.
    """
    result = _drawable(image)
    draw = ImageDraw.Draw(result)
    size = _credit_size(result.width, dpi)
    font = ImageFont.load_default(size)
    corner = (result.width - 3 * size, result.height - 3 * size)
    left, top, right, bottom = draw.multiline_textbbox(
        corner, CREDIT, font=font, anchor="rd", align="right"
    )
    padding = size / 2
    draw.rectangle((left - padding, top - padding, right + padding, bottom + padding), fill="white")
    draw.multiline_text(corner, CREDIT, font=font, anchor="rd", align="right", fill=CREDIT_COLOUR)
    return result


def _credit_size(width: int, dpi: int) -> float:
    """Return the credit's text size in pixels, on an image of this width."""
    size = CREDIT_POINTS / POINTS_PER_INCH * dpi
    draw = ImageDraw.Draw(Image.new("L", (1, 1)))
    left, _, right, _ = draw.multiline_textbbox((0, 0), CREDIT, font=ImageFont.load_default(size))
    # The margin on each side is three times the text size.
    available = width / (right - left + 6 * size)
    return size if available >= 1 else max(size * available, 1)


def _caption_height(width: int, dpi: int) -> int:
    """Return the height of the caption, with room for the credit below it."""
    # The credit's two lines and its margin are just under six times its text size.
    return round(CAPTION_HEIGHT * width + 6 * _credit_size(width, dpi))


def _caption_font() -> Path:
    """Return DejaVu Sans, which comes with Matplotlib.

    Pillow's own font, used for the credit, has no accented letters.
    """
    import matplotlib

    return Path(matplotlib.get_data_path(), "fonts", "ttf", "DejaVuSans.ttf")


def _drawable(image: Image.Image) -> Image.Image:
    """Return a copy in a mode that colours can be drawn on, keeping transparency."""
    return image.convert("RGBA" if image.has_transparency_data else "RGB")


def _paste_on_white(image: Image.Image, mask: Image.Image) -> Image.Image:
    page = Image.new("RGB", image.size, "white")
    page.paste(image.convert("RGB"), mask=mask)
    return page
