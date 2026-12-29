"""Turn a styled map into a clean, print-ready image."""

from typing import cast

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps
from scipy.ndimage import distance_transform_edt

from street_canvas.options import PageSize

MM_PER_INCH = 25.4
POINTS_PER_INCH = 72

# Print cannot carry a link, so the credit names the licence and spells out the address.
# See https://osmfoundation.org/wiki/Licence/Attribution_Guidelines
CREDIT = "Map data © OpenStreetMap contributors (ODbL)\nopenstreetmap.org/copyright"
CREDIT_POINTS = 7
CREDIT_COLOUR = (90, 90, 90)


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


def fit_to_page(image: Image.Image, page_size: PageSize, dpi: int) -> Image.Image:
    """Scale the image to fill a white page, turning the page to suit the image."""
    short, long = (round(side / MM_PER_INCH * dpi) for side in page_size.millimetres)
    page = (long, short) if image.width > image.height else (short, long)
    return ImageOps.pad(image, page, method=Image.Resampling.LANCZOS, color="white")


def add_credit(image: Image.Image, dpi: int) -> Image.Image:
    """Write the OpenStreetMap credit in the bottom right corner.

    The text has the same printed size on every page, and only shrinks if the
    image is too narrow for it. A white box keeps it readable on top of a map.
    """
    result = image.convert("RGBA" if image.has_transparency_data else "RGB")
    draw = ImageDraw.Draw(result)

    def measure(size: float) -> tuple[ImageFont.FreeTypeFont | ImageFont.ImageFont, float]:
        font = ImageFont.load_default(size)
        left, _, right, _ = draw.multiline_textbbox((0, 0), CREDIT, font=font)
        return font, right - left

    size = CREDIT_POINTS / POINTS_PER_INCH * dpi
    font, width = measure(size)
    # The margin on each side is three times the text size.
    available = result.width / (width + 6 * size)
    if available < 1:
        size = max(size * available, 1)
        font, _ = measure(size)

    corner = (result.width - 3 * size, result.height - 3 * size)
    left, top, right, bottom = draw.multiline_textbbox(
        corner, CREDIT, font=font, anchor="rd", align="right"
    )
    padding = size / 2
    draw.rectangle((left - padding, top - padding, right + padding, bottom + padding), fill="white")
    draw.multiline_text(corner, CREDIT, font=font, anchor="rd", align="right", fill=CREDIT_COLOUR)
    return result


def _paste_on_white(image: Image.Image, mask: Image.Image) -> Image.Image:
    page = Image.new("RGB", image.size, "white")
    page.paste(image.convert("RGB"), mask=mask)
    return page
