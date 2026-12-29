# Styles

Choose a style with either a preset or your own prompt:

```console
street-canvas run "Konstanz, Germany" --preset stained-glass
street-canvas run "Konstanz, Germany" --prompt "a charcoal sketch on rough paper"
```

## Presets

Run `street-canvas presets` to see each preset with its full prompt: `flowers`, `graffiti`, `hearts`, `hearts-grey`, `stained-glass`, `techno` and `watercolor`.

They are stored in [`presets.toml`](../src/street_canvas/presets.toml). To add one, add a section with a name and a prompt:

```toml
[charcoal]
prompt = "a charcoal sketch on rough paper"
```

The wording of a prompt affects the result, including its grammar. Changing an existing preset changes the maps it makes.

## Writing a prompt

Describe how the finished picture should look. The existing presets name a technique ("impressionistic style"), then colours, then small motifs ("white flowers").

A prompt must be under 200 bytes and cannot contain `/`, because CLIPstyler uses it as a file name.

## Tuning the result

| Option | Default | Effect |
| --- | --- | --- |
| `--content-weight` | 50 | How strongly to keep the original map. Lower it if the style is too weak, and raise it if the streets become hard to read. |
| `--steps` | 100 | How long to train, in multiples of 50. More steps cost more GPU time. |
| `--size` | 2048 | Longest side in pixels. Larger images need more GPU time and memory. |
| `--line-scale` | 1.0 | Street line width, set when the map is drawn. |

CLIPstyler starts from random values, so two runs with the same options give different pictures.

To try several styles on one map without drawing it again, use the separate commands:

```console
street-canvas render "Konstanz, Germany" -o outputs/konstanz/map.png
street-canvas style outputs/konstanz/map.png -p techno -o outputs/konstanz/techno.png
street-canvas style outputs/konstanz/map.png -p watercolor -o outputs/konstanz/watercolor.png
street-canvas finish outputs/konstanz/techno.png --page-size A3 -o outputs/konstanz/techno-a3.png
```
