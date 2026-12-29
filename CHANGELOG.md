# Changelog

## 0.2.0

The first public release.

- `run` turns a place name into a finished map. `render`, `style`, `upscale` and `finish` repeat each stage on its own.
- Seven named styles, or your own prompt.
- `--page-size` fits the map to a page from A4 to A0.
- `--background` cuts the map out, fades it at the town's boundary, or keeps its surroundings.
- `run` and `finish` write the OpenStreetMap credit in the bottom right corner of the map.
- `--overpass-url` and `STREET_CANVAS_OVERPASS_URL` download streets from another Overpass server.
