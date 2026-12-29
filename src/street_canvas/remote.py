"""GPU functions that run on Modal.

Containers import this module without the package's local dependencies, so only
``modal`` and the standard library may be imported at the top level.
"""

from dataclasses import asdict, dataclass

import modal

# Pinned so that an upstream change cannot alter or break a style.
CLIPSTYLER_REPO = "https://github.com/cyclomon/CLIPstyler"
CLIPSTYLER_COMMIT = "4843cecb13131c94df730f9d7df6c5f8110727a6"
CLIP_REQUIREMENT = "git+https://github.com/openai/CLIP.git@d05afc436d78f1c48dc0dbf8e5980a9d471f35f6"
CLIPSTYLER_DIR = "/opt/CLIPstyler"

# torchsr downloads this file without checking it, and loading it can run code.
RCAN_URL = "https://github.com/Coloquinte/torchSR/releases/download/v1.0.3/rcan_x2.pt"
RCAN_SHA256 = "4c960438ef18242d16cb32f5372a9b01d8a8fdd0360a6268e6237612576c0f76"
TORCH_HOME = "/opt/torch"

TORCH_REQUIREMENTS = ("torch==2.1.2", "torchvision==0.16.2", "numpy<2", "pillow<11")

app = modal.App("street-canvas")

style_image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("git")
    .pip_install(*TORCH_REQUIREMENTS, "ftfy", "regex", "tqdm", CLIP_REQUIREMENT)
    .run_commands(
        f"git clone {CLIPSTYLER_REPO} {CLIPSTYLER_DIR}",
        f"git -C {CLIPSTYLER_DIR} checkout {CLIPSTYLER_COMMIT}",
    )
)

# The checked file goes where torchsr looks before downloading. The build fails if the
# checksum is wrong.
upscale_image = (
    modal.Image.debian_slim(python_version="3.11")
    .pip_install(*TORCH_REQUIREMENTS, "torchsr==1.0.4")
    .env({"TORCH_HOME": TORCH_HOME})
    .run_commands(
        f"mkdir -p {TORCH_HOME}/hub/checkpoints",
        'python -c "from torch.hub import download_url_to_file; '
        f"download_url_to_file('{RCAN_URL}', '{TORCH_HOME}/hub/checkpoints/rcan_x2.pt', "
        f"hash_prefix='{RCAN_SHA256}', progress=False)\"",
    )
)


@dataclass(frozen=True)
class StyleSettings:
    """CLIPstyler training options. Field names match the script's arguments."""

    img_width: int
    img_height: int
    max_step: int = 100
    lambda_c: float = 50  # Content weight: lower values let the prompt dominate.
    lambda_tv: float = 2e-3
    lambda_patch: float = 9000
    lambda_dir: float = 500
    crop_size: int = 128
    num_crops: int = 64
    lr: float = 5e-4
    thresh: float = 0.7


@app.function(image=style_image, gpu="A100-80GB", timeout=1800)
def style_map(content: bytes, prompt: str, settings: StyleSettings) -> bytes:
    """Train CLIPstyler on one image and return the styled JPEG."""
    import subprocess
    import sys
    import tempfile
    from pathlib import Path

    with tempfile.TemporaryDirectory() as folder:
        workdir = Path(folder)
        content_path = workdir / "content.png"
        content_path.write_bytes(content)
        # The script writes its result to ./outputs, named after the prompt.
        outputs = workdir / "outputs"
        outputs.mkdir()
        subprocess.run(
            [
                sys.executable,
                "-u",
                f"{CLIPSTYLER_DIR}/train_CLIPstyler.py",
                f"--content_path={content_path}",
                "--content_name=map",
                "--exp_name=styled",
                f"--text={prompt}",
                *(f"--{name}={value}" for name, value in asdict(settings).items()),
            ],
            cwd=workdir,
            check=True,
        )
        (result,) = outputs.iterdir()
        return result.read_bytes()


@app.function(image=upscale_image, gpu="A100-40GB", timeout=1800)
def upscale_map(content: bytes) -> bytes:
    """Double an image's resolution with the RCAN super-resolution model."""
    import io

    import torch
    from PIL import Image
    from torchsr.models import rcan
    from torchvision.transforms.functional import to_pil_image, to_tensor

    model = rcan(scale=2, pretrained=True).cuda().eval()
    low_res = to_tensor(Image.open(io.BytesIO(content)).convert("RGB")).unsqueeze(0).cuda()
    with torch.inference_mode():
        high_res = model(low_res).squeeze(0).clamp(0, 1).cpu()
    buffer = io.BytesIO()
    to_pil_image(high_res).save(buffer, format="PNG")
    return buffer.getvalue()
