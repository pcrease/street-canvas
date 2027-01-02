# street-canvas

Turn the street network of any town into a stylised, print-ready map.

`street-canvas` downloads a place's streets from OpenStreetMap, draws them in black and white, repaints the drawing to match a text prompt, and prepares the result for printing.

<p align="center">
  <img src="docs/images/example.jpg" alt="A town's street network repainted in green and blue on a white background" width="480">
</p>

## Quick start

You need [uv](https://docs.astral.sh/uv/) and a [Modal](https://modal.com) account. The styling step runs on a Modal GPU, which Modal bills to your account.

Styling one map with the default settings costs about 5 US cents. Modal's free Starter plan includes [$30 of credit a month](https://modal.com/pricing) (as of December 2026), which is enough for hundreds of maps. Modal asks for a payment method before you can use a GPU. Upscaling, larger sizes and more steps cost extra.

```console
git clone https://github.com/pcrease/street-canvas.git
cd street-canvas
uv sync
uv run modal setup
```

Make an A2 poster:

```console
uv run street-canvas run "Konstanz, Germany" --preset flowers --page-size A2
```

The results are saved in `outputs/konstanz-germany-flowers/`. The poster is `final.png`.

Add `--title "Konstanz"` to write the town's name and coordinates below the map.

To try the project without a Modal account, draw the plain map:

```console
uv run street-canvas render "Konstanz, Germany"
```

## Commands

| Command | What it does | Where it runs |
| --- | --- | --- |
| `street-canvas run` | Runs every stage below in one go | Your computer and Modal |
| `street-canvas render` | Draws a place's streets in black and white | Your computer |
| `street-canvas style` | Repaints an image to match a preset or prompt | Modal |
| `street-canvas upscale` | Doubles an image's resolution | Modal |
| `street-canvas finish` | Clears the background, adds a title, fits the map to a page and credits OpenStreetMap | Your computer |
| `street-canvas presets` | Lists the named styles | Your computer |

Add `--help` to any command to see its options, or read the [command reference](docs/cli.md).

## Documentation

- [How it works](docs/how-it-works.md): the stages, the files they write, and the code behind them
- [Styles](docs/styles.md): presets, writing prompts, and tuning the result
- [Command reference](docs/cli.md): every command and option
- [Troubleshooting](docs/troubleshooting.md): common errors and what to do
- [Contributing](CONTRIBUTING.md): setting up, checks, and adding a preset
- [Changelog](CHANGELOG.md): what changed in each version

## Credits

Map data is © OpenStreetMap contributors, available under the [Open Database License](https://www.openstreetmap.org/copyright). If you publish or sell a map, you must credit them. `run` and `finish` write the credit in the bottom right corner of the map. `render` does not, so [finish a plain map](docs/how-it-works.md#openstreetmap-credit) before you share it.

The project builds on [OSMnx](https://github.com/gboeing/osmnx), [CLIPstyler](https://github.com/cyclomon/CLIPstyler), [torchSR](https://github.com/Coloquinte/torchSR) and [rembg](https://github.com/danielgatis/rembg). The original idea for the map rendering came from [beautifulMaps](https://github.com/CarlosLannister/beautifulMaps).

## License

The code is available under the [MIT License](LICENSE). You can use, change, share and sell it, as long as you keep the copyright notice.

The license does not cover the map data, which has its own terms (see [Credits](#credits)), or the libraries and AI models that `street-canvas` downloads.
