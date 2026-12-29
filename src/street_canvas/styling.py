"""Prepare images for the GPU functions in ``remote`` and call them."""

import io
import os
from collections.abc import Iterator
from contextlib import contextmanager

import modal
from PIL import Image

from street_canvas import remote
from street_canvas.errors import StreetCanvasError
from street_canvas.images import open_image

# CLIPstyler uses the prompt as a file name and only saves every 50th step.
MAX_PROMPT_BYTES = 200
STEP_INTERVAL = 50
# Older Modal workspaces default to a version that current clients refuse to build with.
IMAGE_BUILDER_VERSION = "2025.06"


def style_image(
    image: Image.Image,
    prompt: str,
    *,
    size: int = 2048,
    steps: int = 100,
    content_weight: float = 50,
) -> Image.Image:
    """Repaint an image to match a text prompt, using a Modal GPU.

    Args:
        image: The map to restyle.
        prompt: A description of the style.
        size: Longest side of the result, in pixels.
        steps: Training steps, in multiples of 50.
        content_weight: How strongly to preserve the map. Lower favours the prompt.
    """
    check_style_options(prompt, steps)
    width, height = scaled_size(image.size, size)
    resized = image.convert("RGB").resize((width, height), Image.Resampling.LANCZOS)
    settings = remote.StyleSettings(
        img_width=width, img_height=height, max_step=steps, lambda_c=content_weight
    )
    with _modal_session():
        result = remote.style_map.remote(_to_png(resized), prompt, settings)
    return open_image(io.BytesIO(result)).convert("RGB")


def upscale_image(image: Image.Image) -> Image.Image:
    """Double an image's resolution, using a Modal GPU."""
    with _modal_session():
        result = remote.upscale_map.remote(_to_png(image.convert("RGB")))
    return open_image(io.BytesIO(result)).convert("RGB")


def check_style_options(prompt: str, steps: int) -> None:
    """Reject values that would only fail once the GPU is already running."""
    if not prompt.strip():
        raise StreetCanvasError("The prompt is empty.")
    if "/" in prompt or len(prompt.encode()) > MAX_PROMPT_BYTES:
        raise StreetCanvasError(
            f"The prompt must be under {MAX_PROMPT_BYTES} bytes and contain no '/'."
        )
    if steps < STEP_INTERVAL or steps % STEP_INTERVAL:
        raise StreetCanvasError(f"Steps must be a multiple of {STEP_INTERVAL}.")


def scaled_size(size: tuple[int, int], longest: int) -> tuple[int, int]:
    """Scale to a longest side, rounding to the multiples of 8 CLIPstyler needs."""
    factor = longest / max(size)
    width, height = (max(8, round(side * factor / 8) * 8) for side in size)
    return width, height


@contextmanager
def _modal_session() -> Iterator[None]:
    if not modal.config.config.get("image_builder_version"):
        os.environ["MODAL_IMAGE_BUILDER_VERSION"] = IMAGE_BUILDER_VERSION
    try:
        with modal.enable_output(), remote.app.run():
            yield
    except modal.exception.AuthError as error:
        raise StreetCanvasError("Modal is not set up. Run `modal setup` and try again.") from error
    except modal.exception.Error as error:
        raise StreetCanvasError(f"The Modal job failed: {error}") from error


def _to_png(image: Image.Image) -> bytes:
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()
