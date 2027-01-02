"""The ``street-canvas`` command line."""

import logging
import re
import sys
import unicodedata
from importlib.metadata import version
from pathlib import Path
from typing import TYPE_CHECKING, Annotated

import typer
from PIL import Image

from street_canvas.errors import StreetCanvasError
from street_canvas.finish import (
    add_caption,
    add_credit,
    check_caption,
    fade_to_boundary,
    fit_to_page,
    remove_background,
)
from street_canvas.images import open_image, save_image
from street_canvas.options import Background, NetworkType, PageSize
from street_canvas.presets import load_presets, resolve_prompt

if TYPE_CHECKING:
    from street_canvas.network import Place

# OSMnx and Modal are imported inside the commands that need them, which keeps
# `--help` and `presets` fast.

app = typer.Typer(
    name="street-canvas",
    help="Turn the street network of any town into a stylised, print-ready map.",
    no_args_is_help=True,
    pretty_exceptions_enable=False,
)

PlaceArg = Annotated[
    str,
    typer.Argument(help="Place to draw, for example 'Tuttlingen, Germany'.", show_default=False),
]
ImageArg = Annotated[
    Path, typer.Argument(help="Image to read.", exists=True, dir_okay=False, show_default=False)
]
OutputOpt = Annotated[Path, typer.Option("--output", "-o", help="Image to write.")]
DpiOpt = Annotated[int, typer.Option(help="Print resolution in dots per inch.", min=10, max=1200)]
MatchOpt = Annotated[
    int | None,
    typer.Option(
        help="Which search result to draw, if the name matches several places. "
        "Defaults to the first one that is an area.",
        min=1,
    ),
]
NetworkOpt = Annotated[NetworkType, typer.Option(help="Which streets to include.")]
LineScaleOpt = Annotated[
    float, typer.Option(help="Multiplier for street line widths.", min=0.1, max=20)
]
PresetOpt = Annotated[
    str | None, typer.Option("--preset", "-p", help="Named style. See `street-canvas presets`.")
]
PromptOpt = Annotated[str | None, typer.Option(help="Your own description of a style.")]
SizeOpt = Annotated[
    int, typer.Option(help="Longest side of the styled image, in pixels.", min=256, max=4096)
]
StepsOpt = Annotated[int, typer.Option(help="Training steps, in multiples of 50.", min=50)]
WeightOpt = Annotated[
    float,
    typer.Option(help="How strongly to keep the original map. Lower favours the prompt.", min=0),
]
BackgroundOpt = Annotated[
    Background,
    typer.Option(
        help="How to clear the surroundings: cut out with rembg, fade at the "
        "place's boundary, or keep them."
    ),
]
PageOpt = Annotated[PageSize | None, typer.Option(help="Fit the result to a paper size.")]
TitleOpt = Annotated[
    str | None, typer.Option(help="Title to write below the map. Left out by default.")
]


def _show_version(show: bool) -> None:
    if show:
        typer.echo(version("street-canvas"))
        raise typer.Exit


@app.callback()
def configure(
    verbose: Annotated[
        bool, typer.Option("--verbose", "-v", help="Show progress from the map download.")
    ] = False,
    overpass_url: Annotated[
        str | None,
        typer.Option(
            envvar="STREET_CANVAS_OVERPASS_URL",
            help="Download streets from another Overpass server, "
            "for example https://overpass.private.coffee/api.",
        ),
    ] = None,
    _version: Annotated[
        bool,
        typer.Option(
            "--version", help="Show the version and exit.", callback=_show_version, is_eager=True
        ),
    ] = False,
) -> None:
    """Turn the street network of any town into a stylised, print-ready map."""
    if verbose:
        logging.basicConfig(level=logging.INFO, format="%(name)s: %(message)s")
        import osmnx as ox

        ox.settings.log_console = True
    if overpass_url is not None:
        from street_canvas.network import use_overpass_server

        use_overpass_server(overpass_url)


@app.command()
def run(
    place: PlaceArg,
    preset: PresetOpt = None,
    prompt: PromptOpt = None,
    output_dir: Annotated[
        Path | None,
        typer.Option(help="Folder for the results. Defaults to outputs/<place>-<style>."),
    ] = None,
    match: MatchOpt = None,
    network_type: NetworkOpt = NetworkType.ALL,
    line_scale: LineScaleOpt = 1.0,
    size: SizeOpt = 2048,
    steps: StepsOpt = 100,
    content_weight: WeightOpt = 50,
    upscale: Annotated[
        bool, typer.Option("--upscale", help="Double the styled image's resolution.")
    ] = False,
    background: BackgroundOpt = Background.REMBG,
    title: TitleOpt = None,
    subtitle: Annotated[
        str | None,
        typer.Option(
            help="Smaller text under the title. Defaults to the place's coordinates. "
            'Use "" for none.'
        ),
    ] = None,
    page_size: PageOpt = None,
    dpi: DpiOpt = 300,
) -> None:
    """Render, style and finish a map in one go.

    Every stage's image is kept in the output folder, so you can repeat a later
    stage on its own. Running the same place and style again replaces them.
    """
    from street_canvas.styling import check_style_options, style_image, upscale_image

    style = resolve_prompt(preset, prompt)
    check_style_options(style, steps)
    check_caption(title, subtitle)
    folder = output_dir or Path("outputs") / f"{slugify(place)}-{slugify(preset or style)}"
    map_path, mask_path = folder / "map.png", folder / "boundary.png"

    area = _render(place, map_path, mask_path, match, network_type, line_scale, dpi)

    typer.echo("Styling on Modal...")
    styled = style_image(
        open_image(map_path), style, size=size, steps=steps, content_weight=content_weight
    )
    _save(styled, folder / "styled.png")
    if upscale:
        typer.echo("Upscaling on Modal...")
        styled = upscale_image(styled)
        _save(styled, folder / "upscaled.png")

    typer.echo("Finishing...")
    if background is Background.REMBG:
        styled = remove_background(styled)
    elif background is Background.BOUNDARY:
        styled = fade_to_boundary(styled, open_image(mask_path))
    if subtitle is None:
        subtitle = area.coordinates
    _save(_lay_out(styled, title, subtitle, page_size, dpi), folder / "final.png", dpi)


@app.command()
def render(
    place: PlaceArg,
    output: OutputOpt = Path("outputs/map.png"),
    mask: Annotated[
        Path | None,
        typer.Option(help="Where to write the boundary mask. Skipped by default."),
    ] = None,
    match: MatchOpt = None,
    network_type: NetworkOpt = NetworkType.ALL,
    line_scale: LineScaleOpt = 1.0,
    dpi: DpiOpt = 300,
) -> None:
    """Draw a place's streets in black and white."""
    _render(place, output, mask, match, network_type, line_scale, dpi)


@app.command()
def style(
    image: ImageArg,
    preset: PresetOpt = None,
    prompt: PromptOpt = None,
    output: OutputOpt = Path("outputs/styled.png"),
    size: SizeOpt = 2048,
    steps: StepsOpt = 100,
    content_weight: WeightOpt = 50,
) -> None:
    """Repaint an image to match a preset or prompt. Runs on a Modal GPU."""
    from street_canvas.styling import style_image

    result = style_image(
        open_image(image),
        resolve_prompt(preset, prompt),
        size=size,
        steps=steps,
        content_weight=content_weight,
    )
    _save(result, output)


@app.command()
def upscale(image: ImageArg, output: OutputOpt = Path("outputs/upscaled.png")) -> None:
    """Double an image's resolution. Runs on a Modal GPU."""
    from street_canvas.styling import upscale_image

    _save(upscale_image(open_image(image)), output)


@app.command()
def finish(
    image: ImageArg,
    output: OutputOpt = Path("outputs/final.png"),
    background: BackgroundOpt = Background.REMBG,
    mask: Annotated[
        Path | None,
        typer.Option(
            help="Boundary mask from `render`. Needed for --background boundary.",
            exists=True,
            dir_okay=False,
        ),
    ] = None,
    fade: Annotated[
        float,
        typer.Option(help="Width of the boundary fade, as a share of the image.", min=0, max=1),
    ] = 0.05,
    title: TitleOpt = None,
    subtitle: Annotated[str | None, typer.Option(help="Smaller text under the title.")] = None,
    page_size: PageOpt = None,
    dpi: DpiOpt = 300,
) -> None:
    """Clear the background, lay out the page and credit OpenStreetMap."""
    if background is Background.BOUNDARY and mask is None:
        raise StreetCanvasError("--background boundary needs the mask that `render --mask` writes.")
    check_caption(title, subtitle)
    result = open_image(image)
    if background is Background.REMBG:
        result = remove_background(result)
    elif background is Background.BOUNDARY and mask is not None:
        result = fade_to_boundary(result, open_image(mask), fade)
    _save(_lay_out(result, title, subtitle, page_size, dpi), output, dpi)


@app.command()
def presets() -> None:
    """List the named styles."""
    entries = load_presets()
    width = max(map(len, entries))
    for name, prompt in entries.items():
        typer.echo(f"{name:<{width}}  {prompt}")


def slugify(text: str) -> str:
    """Return a short, lower-case, file-safe version of ``text``."""
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")[:60].strip("-") or "map"


def _render(
    place: str,
    output: Path,
    mask: Path | None,
    match: int | None,
    network_type: NetworkType,
    line_scale: float,
    dpi: int,
) -> "Place":
    from street_canvas.network import fetch_place
    from street_canvas.render import render_map

    typer.echo(f"Downloading streets for {place}...")
    area = fetch_place(place, network_type, match)
    typer.echo(f"Found {area.name} ({area.coordinates})")
    typer.echo("Drawing map...")
    rendered = render_map(area, dpi=dpi, line_scale=line_scale)
    _save(rendered.image, output, dpi)
    if mask is not None:
        _save(rendered.boundary_mask, mask)
    return area


def _lay_out(
    image: Image.Image,
    title: str | None,
    subtitle: str | None,
    page_size: PageSize | None,
    dpi: int,
) -> Image.Image:
    if page_size is not None:
        image = fit_to_page(image, page_size, dpi, captioned=title is not None)
    if title is not None:
        image = add_caption(image, title, subtitle, dpi)
    return add_credit(image, dpi)


def _save(image: Image.Image, path: Path, dpi: int | None = None) -> None:
    save_image(image, path, dpi)
    typer.echo(f"Wrote {path}")


def main() -> None:
    """Run the command line, printing expected errors without a traceback."""
    try:
        app()
    except StreetCanvasError as error:
        typer.secho(f"Error: {error}", fg=typer.colors.RED, err=True)
        sys.exit(1)
