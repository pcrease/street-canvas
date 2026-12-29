import contextlib
import io
import os
from types import SimpleNamespace

import pytest
from PIL import Image

from street_canvas import remote, styling
from street_canvas.errors import StreetCanvasError


@pytest.mark.parametrize(
    ("size", "expected"),
    [((8700, 8700), (2048, 2048)), ((8700, 6500), (2048, 1528)), ((10, 9000), (8, 2048))],
)
def test_scaled_size_keeps_proportions_in_multiples_of_eight(size, expected):
    assert styling.scaled_size(size, 2048) == expected


@pytest.mark.parametrize(
    ("prompt", "steps"), [("", 100), ("red/blue", 100), ("x" * 201, 100), ("ok", 120), ("ok", 0)]
)
def test_bad_style_options_are_rejected_before_using_a_gpu(prompt, steps):
    with pytest.raises(StreetCanvasError):
        styling.check_style_options(prompt, steps)


def test_style_image_sends_a_resized_map(monkeypatch):
    sent = {}

    def fake_remote(content, prompt, settings):
        sent.update(size=Image.open(io.BytesIO(content)).size, prompt=prompt, settings=settings)
        return content

    monkeypatch.setattr(styling, "_modal_session", contextlib.nullcontext)
    monkeypatch.setattr(remote, "style_map", SimpleNamespace(remote=fake_remote))

    result = styling.style_image(
        Image.new("RGB", (400, 200)), "hearts", size=1024, steps=150, content_weight=20
    )

    assert result.size == sent["size"] == (1024, 512)
    assert sent["prompt"] == "hearts"
    settings = sent["settings"]
    assert (settings.img_width, settings.img_height) == (1024, 512)
    assert (settings.max_step, settings.lambda_c) == (150, 20)


@pytest.mark.parametrize(("chosen", "expected"), [(None, "2025.06"), ("custom", "custom")])
def test_modal_session_only_sets_a_missing_image_builder(monkeypatch, chosen, expected):
    # Setting it first makes monkeypatch restore the variable afterwards.
    monkeypatch.setenv("MODAL_IMAGE_BUILDER_VERSION", chosen or "")
    monkeypatch.setattr(remote.app, "run", contextlib.nullcontext)

    with styling._modal_session():
        assert os.environ["MODAL_IMAGE_BUILDER_VERSION"] == expected
