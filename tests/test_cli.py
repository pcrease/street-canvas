import sys

import osmnx as ox
import pytest
from PIL import Image
from typer.testing import CliRunner

from street_canvas import cli, network, styling
from street_canvas.presets import load_presets


@pytest.fixture
def workdir(tmp_path, monkeypatch, place):
    """An empty working directory, with the network and GPU calls replaced."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(network, "fetch_place", lambda query, network_type, match: place)
    monkeypatch.setattr(styling, "style_image", lambda image, prompt, **options: image)
    monkeypatch.setattr(
        styling, "upscale_image", lambda image: image.resize((image.width * 2, image.height * 2))
    )
    return tmp_path


def invoke(*args: str):
    return CliRunner().invoke(cli.app, args, catch_exceptions=False)


def test_presets_lists_every_style():
    result = invoke("presets")
    assert result.exit_code == 0
    for name, prompt in load_presets().items():
        assert name in result.output
        assert prompt in result.output


def test_render_writes_map_and_mask(workdir):
    result = invoke("render", "Testville", "-o", "a/map.png", "--mask", "a/mask.png", "--dpi", "20")
    assert result.exit_code == 0
    assert "Found Testville, Testland" in result.output
    with Image.open(workdir / "a/map.png") as image:
        assert image.info["dpi"] == pytest.approx((20, 20), abs=0.1)
    assert (workdir / "a/mask.png").exists()


@pytest.mark.parametrize("source", ["option", "environment"])
def test_overpass_server_can_be_changed(workdir, monkeypatch, source):
    # Register the current values, so that they are restored after the test.
    monkeypatch.setattr(ox.settings, "overpass_url", ox.settings.overpass_url)
    monkeypatch.setattr(ox.settings, "overpass_rate_limit", True)
    options = []
    if source == "option":
        options = ["--overpass-url", "https://example.com/api/"]
    else:
        monkeypatch.setenv("STREET_CANVAS_OVERPASS_URL", "https://example.com/api/")

    result = invoke(*options, "render", "Testville", "--dpi", "20")

    assert result.exit_code == 0
    assert ox.settings.overpass_url == "https://example.com/api"
    assert ox.settings.overpass_rate_limit is False


def test_run_keeps_each_stage(workdir):
    result = invoke(
        "run", "Tuttlingen, Germany", "-p", "hearts", "--background", "boundary",
        "--upscale", "--page-size", "A4", "--dpi", "20",
    )  # fmt: skip
    assert result.exit_code == 0
    folder = workdir / "outputs/tuttlingen-germany-hearts"
    names = {path.name for path in folder.iterdir()}
    assert names == {"map.png", "boundary.png", "styled.png", "upscaled.png", "final.png"}
    with Image.open(folder / "final.png") as image:
        assert sorted(image.size) == [165, 234]
        corner = image.crop((image.width // 2, image.height * 9 // 10, *image.size))
        assert corner.convert("L").getextrema()[0] < 255


@pytest.mark.parametrize(
    ("options", "expected"),
    [
        ([], None),
        (["--title", "Test"], ("Test", "47.9800° N, 8.8000° E")),
        (["--title", "Test", "--subtitle", "Hi"], ("Test", "Hi")),
        (["--title", "Test", "--subtitle", ""], ("Test", "")),
    ],
)
def test_run_captions_the_map_with_its_coordinates(workdir, monkeypatch, options, expected):
    captions = []

    def record(image, title, subtitle, dpi):
        captions.append((title, subtitle))
        return image

    monkeypatch.setattr(cli, "add_caption", record)
    result = invoke(
        "run", "Testville", "-p", "hearts", "--background", "keep", "--dpi", "20", *options
    )  # fmt: skip
    assert result.exit_code == 0
    assert captions == ([expected] if expected else [])


def test_finish_writes_a_caption_on_the_page(workdir):
    Image.new("RGB", (200, 300), "white").save("in.png")
    result = invoke(
        "finish", "in.png", "-o", "out.png", "--background", "keep",
        "--title", "Testville", "--page-size", "A4", "--dpi", "50",
    )  # fmt: skip
    assert result.exit_code == 0
    with Image.open("out.png") as image:
        assert image.size == (413, 585)
        centre = image.crop((150, 480, 260, 540))
        assert centre.convert("L").getextrema()[0] < 128


def test_finish_adds_the_credit(workdir):
    Image.new("RGB", (800, 800), "white").save("in.png")
    result = invoke("finish", "in.png", "-o", "out.png", "--background", "keep")
    assert result.exit_code == 0
    with Image.open("out.png") as image:
        assert image.convert("L").getextrema()[0] < 128


@pytest.mark.parametrize(
    ("args", "message"),
    [
        (["run", "Testville"], "Give either --preset or --prompt"),
        (["run", "Testville", "-p", "hearts", "--prompt", "x"], "Give either --preset or --prompt"),
        (["run", "Testville", "-p", "nope"], "Unknown preset 'nope'"),
        (["run", "Testville", "--prompt", "x", "--steps", "70"], "multiple of 50"),
        (["run", "Testville", "-p", "hearts", "--title", "東京"], "caption font has no"),
        (["finish", "in.png", "--subtitle", "x"], "needs a --title"),
        (["finish", "in.png", "--background", "boundary"], "needs the mask"),
    ],
)
def test_mistakes_give_a_short_error(workdir, monkeypatch, capsys, args, message):
    Image.new("RGB", (8, 8)).save("in.png")
    monkeypatch.setattr(sys, "argv", ["street-canvas", *args])
    with pytest.raises(SystemExit) as exit_info:
        cli.main()
    assert exit_info.value.code == 1
    assert message in capsys.readouterr().err
    assert not (workdir / "outputs").exists()


@pytest.mark.parametrize(
    ("text", "expected"),
    [("Tuttlingen, Germany", "tuttlingen-germany"), ("Köln", "koln"), ("東京", "map")],
)
def test_slugify(text, expected):
    assert cli.slugify(text) == expected
