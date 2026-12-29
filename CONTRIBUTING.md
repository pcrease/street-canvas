# Contributing

## Setting up

Install [uv](https://docs.astral.sh/uv/), then:

```console
uv sync
```

This installs the Python version in `.python-version`, the dependencies in `uv.lock`, and the development tools.

## Checks

CI runs these on every pull request:

```console
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest
```

The tests use a small made-up street grid and replace the Modal calls, so they need no network, account or GPU. They do not cover the code that runs inside the containers. After changing `remote.py`, test it for real:

```console
uv run street-canvas style docs/images/example.jpg --preset hearts --size 512 --steps 50
uv run street-canvas upscale outputs/styled.png
```

## Changing the command line

`docs/cli.md` is generated. After changing a command or option, run:

```console
uv run typer street_canvas.cli utils docs --name street-canvas --title "Command reference" --output docs/cli.md
```

## Conventions

- Raise `StreetCanvasError` for problems the user can fix. It is shown as a short message without a traceback.
- Check options before starting a Modal job, so that mistakes do not cost GPU time.
- Import slow libraries inside the command that needs them, so that `--help` stays fast.
- Record changes that users will notice in `CHANGELOG.md`.
