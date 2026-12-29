"""Named style prompts, stored in ``presets.toml``."""

import tomllib
from importlib.resources import files

from street_canvas.errors import StreetCanvasError


def load_presets() -> dict[str, str]:
    """Return every preset as a mapping of name to prompt."""
    data = tomllib.loads(
        files("street_canvas").joinpath("presets.toml").read_text(encoding="utf-8")
    )
    return {name: entry["prompt"] for name, entry in data.items()}


def resolve_prompt(preset: str | None, prompt: str | None) -> str:
    """Return the prompt to use, given exactly one of a preset name or a free-text prompt."""
    if (preset is None) == (prompt is None):
        raise StreetCanvasError("Give either --preset or --prompt, and not both.")
    if prompt is not None:
        return prompt
    presets = load_presets()
    if preset not in presets:
        raise StreetCanvasError(f"Unknown preset {preset!r}. Choose from: {', '.join(presets)}.")
    return presets[preset]
