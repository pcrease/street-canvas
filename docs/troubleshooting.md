# Troubleshooting

Add `-v` before the command, as in `street-canvas -v render "Berlin, Germany"`, to see each request to OpenStreetMap.

## Could not get a map of a place

OpenStreetMap found no match, or the match is a point rather than an area. Add the region or country to the name, and check that searching for it on [openstreetmap.org](https://www.openstreetmap.org) shows an outline.

## The map shows the wrong area

Many towns share their name with a district. For example, "Tuttlingen, Germany" matches the whole district of Tuttlingen before the town. The command prints the full name of the area it found. To draw a different one, choose another search result:

```console
street-canvas render "Tuttlingen, Germany" --match 1
```

## Could not reach OpenStreetMap

The public servers are shared and sometimes busy. Wait a few minutes and try again. If it keeps failing, check that your network allows `nominatim.openstreetmap.org` and `overpass-api.de`.

You can also download the streets from another [public Overpass server](https://wiki.openstreetmap.org/wiki/Overpass_API#Public_Overpass_API_instances). Put the option before the command, or set `STREET_CANVAS_OVERPASS_URL` to use it every time:

```console
street-canvas --overpass-url https://overpass.private.coffee/api render "Konstanz, Germany"
```

## Large cities are slow

The default includes every path. Use `--network-type drive` to include only roads for cars.

## Modal is not set up

Run `uv run modal setup` and follow the link to sign in.

## Modal cannot connect from behind a proxy

Modal uses the proxy in `HTTPS_PROXY`. If the proxy inspects TLS traffic, set `MODAL_EXTRA_CA_CERT_FILE` to a PEM file with the proxy's certificate.

## The Modal job failed

The container's output is shown above the error. If it ran out of GPU memory, use a smaller `--size`, or run without `--upscale`.

## The cutout removes part of the map

The `rembg` model guesses which part of the picture is the subject. Use the town's boundary instead:

```console
street-canvas finish outputs/<folder>/styled.png --background boundary --mask outputs/<folder>/boundary.png
```

## The first cutout takes a long time

`rembg` downloads its model the first time you use it.
