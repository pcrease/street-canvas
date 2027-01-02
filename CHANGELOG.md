# Changelog

## Unreleased

- `--title` and `--subtitle` on `run` and `finish` write a caption below the map. `run` uses the place's coordinates as the subtitle unless you give one.
- `run` and `render` print the coordinates of the place they found.
- Images must be PNG, JPEG, TIFF or WebP. Other formats are refused, because reading some of them can run other programs.
- The upscaling model's checksum is verified before it is used.

## 0.2.0

The first public release.

- `run` turns a place name into a finished map. `render`, `style`, `upscale` and `finish` repeat each stage on its own.
- Seven named styles, or your own prompt.
- `--page-size` fits the map to a page from A4 to A0.
- `--background` cuts the map out, fades it at the town's boundary, or keeps its surroundings.
- `run` and `finish` write the OpenStreetMap credit in the bottom right corner of the map.
- `--overpass-url` and `STREET_CANVAS_OVERPASS_URL` download streets from another Overpass server.
