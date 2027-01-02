# Command reference

Turn the street network of any town into a stylised, print-ready map.

**Usage**:

```console
$ street-canvas [OPTIONS] COMMAND [ARGS]...
```

**Options**:

* `-v, --verbose`: Show progress from the map download.
* `--overpass-url <str>`: Download streets from another Overpass server, for example https://overpass.private.coffee/api.  [env var: STREET_CANVAS_OVERPASS_URL]
* `--version`: Show the version and exit.
* `--install-completion`: Install completion for the current shell.
* `--show-completion`: Show completion for the current shell, to copy it or customize the installation.
* `--help`: Show this message and exit.

**Commands**:

* `run`: Render, style and finish a map in one go.
* `render`: Draw a place&#x27;s streets in black and white.
* `style`: Repaint an image to match a preset or prompt.
* `upscale`: Double an image&#x27;s resolution.
* `finish`: Clear the background, lay out the page and...
* `presets`: List the named styles.

## `street-canvas run`

Render, style and finish a map in one go.

Every stage&#x27;s image is kept in the output folder, so you can repeat a later
stage on its own. Running the same place and style again replaces them.

**Usage**:

```console
$ street-canvas run [OPTIONS] {place}
```

**Arguments**:

* `place <str>`: Place to draw, for example &#x27;Tuttlingen, Germany&#x27;.  [required]

**Options**:

* `-p, --preset <str>`: Named style. See `street-canvas presets`.
* `--prompt <str>`: Your own description of a style.
* `--output-dir <path>`: Folder for the results. Defaults to outputs/&lt;place&gt;-&lt;style&gt;.
* `--match <int range>`: Which search result to draw, if the name matches several places. Defaults to the first one that is an area.  [x&gt;=1]
* `--network-type <all|all_public|bike|drive|drive_service|walk>`: Which streets to include.  [default: all]
* `--line-scale <float range>`: Multiplier for street line widths.  [default: 1.0; 0.1&lt;=x&lt;=20]
* `--size <int range>`: Longest side of the styled image, in pixels.  [default: 2048; 256&lt;=x&lt;=4096]
* `--steps <int range>`: Training steps, in multiples of 50.  [default: 100; x&gt;=50]
* `--content-weight <float range>`: How strongly to keep the original map. Lower favours the prompt.  [default: 50; x&gt;=0]
* `--upscale`: Double the styled image&#x27;s resolution.
* `--background <rembg|boundary|keep>`: How to clear the surroundings: cut out with rembg, fade at the place&#x27;s boundary, or keep them.  [default: rembg]
* `--title <str>`: Title to write below the map. Left out by default.
* `--subtitle <str>`: Smaller text under the title. Defaults to the place&#x27;s coordinates. Use &quot;&quot; for none.
* `--page-size <A0|A1|A2|A3|A4>`: Fit the result to a paper size.
* `--dpi <int range>`: Print resolution in dots per inch.  [default: 300; 10&lt;=x&lt;=1200]
* `--help`: Show this message and exit.

## `street-canvas render`

Draw a place&#x27;s streets in black and white.

**Usage**:

```console
$ street-canvas render [OPTIONS] {place}
```

**Arguments**:

* `place <str>`: Place to draw, for example &#x27;Tuttlingen, Germany&#x27;.  [required]

**Options**:

* `-o, --output <path>`: Image to write.  [default: outputs/map.png]
* `--mask <path>`: Where to write the boundary mask. Skipped by default.
* `--match <int range>`: Which search result to draw, if the name matches several places. Defaults to the first one that is an area.  [x&gt;=1]
* `--network-type <all|all_public|bike|drive|drive_service|walk>`: Which streets to include.  [default: all]
* `--line-scale <float range>`: Multiplier for street line widths.  [default: 1.0; 0.1&lt;=x&lt;=20]
* `--dpi <int range>`: Print resolution in dots per inch.  [default: 300; 10&lt;=x&lt;=1200]
* `--help`: Show this message and exit.

## `street-canvas style`

Repaint an image to match a preset or prompt. Runs on a Modal GPU.

**Usage**:

```console
$ street-canvas style [OPTIONS] {image}
```

**Arguments**:

* `image <file>`: Image to read.  [required]

**Options**:

* `-p, --preset <str>`: Named style. See `street-canvas presets`.
* `--prompt <str>`: Your own description of a style.
* `-o, --output <path>`: Image to write.  [default: outputs/styled.png]
* `--size <int range>`: Longest side of the styled image, in pixels.  [default: 2048; 256&lt;=x&lt;=4096]
* `--steps <int range>`: Training steps, in multiples of 50.  [default: 100; x&gt;=50]
* `--content-weight <float range>`: How strongly to keep the original map. Lower favours the prompt.  [default: 50; x&gt;=0]
* `--help`: Show this message and exit.

## `street-canvas upscale`

Double an image&#x27;s resolution. Runs on a Modal GPU.

**Usage**:

```console
$ street-canvas upscale [OPTIONS] {image}
```

**Arguments**:

* `image <file>`: Image to read.  [required]

**Options**:

* `-o, --output <path>`: Image to write.  [default: outputs/upscaled.png]
* `--help`: Show this message and exit.

## `street-canvas finish`

Clear the background, lay out the page and credit OpenStreetMap.

**Usage**:

```console
$ street-canvas finish [OPTIONS] {image}
```

**Arguments**:

* `image <file>`: Image to read.  [required]

**Options**:

* `-o, --output <path>`: Image to write.  [default: outputs/final.png]
* `--background <rembg|boundary|keep>`: How to clear the surroundings: cut out with rembg, fade at the place&#x27;s boundary, or keep them.  [default: rembg]
* `--mask <file>`: Boundary mask from `render`. Needed for --background boundary.
* `--fade <float range>`: Width of the boundary fade, as a share of the image.  [default: 0.05; 0&lt;=x&lt;=1]
* `--title <str>`: Title to write below the map. Left out by default.
* `--subtitle <str>`: Smaller text under the title.
* `--page-size <A0|A1|A2|A3|A4>`: Fit the result to a paper size.
* `--dpi <int range>`: Print resolution in dots per inch.  [default: 300; 10&lt;=x&lt;=1200]
* `--help`: Show this message and exit.

## `street-canvas presets`

List the named styles.

**Usage**:

```console
$ street-canvas presets [OPTIONS]
```

**Options**:

* `--help`: Show this message and exit.
