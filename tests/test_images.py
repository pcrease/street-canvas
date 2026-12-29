import io

import pytest
from PIL import EpsImagePlugin, Image

from street_canvas.errors import StreetCanvasError
from street_canvas.images import INPUT_FORMATS, open_image

EPS = b"%!PS-Adobe-3.0 EPSF-3.0\n%%BoundingBox: 0 0 20 20\n%%EndComments\nshowpage\n%%EOF\n"


@pytest.mark.parametrize("format_name", INPUT_FORMATS)
def test_open_image_reads_common_formats(tmp_path, format_name):
    path = tmp_path / "map"
    Image.new("RGB", (4, 3)).save(path, format=format_name)

    assert open_image(path).size == (4, 3)


def test_postscript_named_png_never_reaches_ghostscript(tmp_path, monkeypatch):
    def fail(*args, **kwargs):
        pytest.fail("Ghostscript was called")

    monkeypatch.setattr(EpsImagePlugin, "Ghostscript", fail)
    path = tmp_path / "map.png"
    path.write_bytes(EPS)

    with pytest.raises(StreetCanvasError, match="must be a PNG"):
        open_image(path)
    with pytest.raises(StreetCanvasError, match="image from Modal"):
        open_image(io.BytesIO(EPS))
