# How it works

`street-canvas run` passes a map through four stages. Each stage reads an image and writes an image, so you can repeat any of them with its own command.

```mermaid
flowchart LR
    osm[(OpenStreetMap)] --> render
    render -->|map.png| styling[style]
    styling -->|styled.png| upscale["upscale (optional)"]
    upscale -->|upscaled.png| finish
    render -->|boundary.png| finish
    finish --> final[final.png]
```

By default the files go in `outputs/<place>-<style>/`. Running the same place and style again replaces them.

## Render

The code is in [`network.py`](../src/street_canvas/network.py) and [`render.py`](../src/street_canvas/render.py).

1. OSMnx looks up the place and downloads its boundary and streets. Responses are cached in `cache/`, so a repeat run does not download them again.
2. The network is simplified. Points that only describe a bend are folded into their street, and junctions within 10 map units of each other become one.
3. The streets are drawn in Web Mercator (EPSG:3857), the projection used by most web maps. Longer streets get thicker lines.
4. A 600 pixel white border is added.

The longest side of the drawing is 25 inches before the border, so at the default 300 DPI it is 7,500 pixels.

The stage can also write a boundary mask. This is a small image, white inside the town's boundary and black outside, that lines up with the map.

## Style

The code is in [`styling.py`](../src/street_canvas/styling.py), which runs on your computer, and [`remote.py`](../src/street_canvas/remote.py), which runs on Modal.

[CLIPstyler](https://github.com/cyclomon/CLIPstyler) trains a small network on your one image until the result matches the prompt. This needs a GPU, so the map is sent to a Modal container with an A100 and the styled image is sent back. Nothing is stored on Modal between runs.

The map is scaled to 2,048 pixels on its longest side first, because the time and memory needed grow with the image. Change this with `--size`.

## Upscale

This optional stage doubles the resolution with the RCAN super-resolution model, also on Modal. Use it for larger prints.

## Finish

The code is in [`finish.py`](../src/street_canvas/finish.py). There are three ways to clear the area around the map:

| `--background` | What it does |
| --- | --- |
| `rembg` (default) | Finds the map with the U2-Net model and cuts it out |
| `boundary` | Fades to white outside the town's boundary, using the mask from the render stage |
| `keep` | Leaves the background as it is |

`--page-size` then places the image on a white page from A4 to A0, without stretching it. The page is portrait or landscape to suit the map.

### Title

`--title` writes a title below the map, with a smaller subtitle under it. `run` uses the place's coordinates as the subtitle. Set your own with `--subtitle`, or use `--subtitle ""` for none:

```console
street-canvas run "Konstanz, Germany" --preset flowers --page-size A2 --title "Konstanz"
```

`finish` only has the image, so it does not know the coordinates. `run` and `render` print them after the place's name, ready to copy. This adds a title to a map you have already styled, without using the GPU again:

```console
street-canvas finish outputs/konstanz-germany-flowers/styled.png --page-size A2 --title "Konstanz" --subtitle "47.6592° N, 9.1751° E"
```

On a page, the map is fitted into the space above the title. Without `--page-size`, the image is made taller instead. A long title is shrunk to fit on one line.

The font is DejaVu Sans, which covers Latin, Greek, Cyrillic and several other alphabets, but not Chinese, Japanese or Korean. The command stops before styling if it cannot write the title.

### OpenStreetMap credit

The last step writes this in the bottom right corner:

> Map data © OpenStreetMap contributors (ODbL)<br>
> openstreetmap.org/copyright

OpenStreetMap's [licence](https://www.openstreetmap.org/copyright) and [attribution guidelines](https://osmfoundation.org/wiki/Licence/Attribution_Guidelines) ask for a readable credit on any map you share. The address is written out because a printed map cannot carry a link. The text is 7 points high at the chosen `--dpi`, and smaller only if the image is too narrow for it.

The images from the earlier stages have no credit, because styling would repaint it. To share a plain map, finish it first:

```console
street-canvas finish outputs/map.png --background keep --page-size A2
```

### Print size and sharpness

Fitting an image to a page enlarges it if needed, which does not add detail. An A2 page at 300 DPI is 7,016 pixels on its long side, and a styled map is 2,048 pixels, or 4,096 after `--upscale`.

## Code layout

| File | Purpose |
| --- | --- |
| `cli.py` | Commands, options and messages |
| `network.py` | Downloading and simplifying streets |
| `render.py` | Drawing the map and boundary mask |
| `styling.py` | Preparing images for Modal and calling it |
| `remote.py` | The GPU functions and their container images |
| `finish.py` | Background removal, page layout, the title and the OpenStreetMap credit |
| `presets.toml`, `presets.py` | Named styles |
| `options.py` | Choices shared by the command line and the library |
| `images.py` | Reading and writing images |
| `errors.py` | The error type shown without a traceback |

`remote.py` is imported inside the Modal containers, which do not have the local dependencies. It must only import `modal` and the standard library at the top level.
