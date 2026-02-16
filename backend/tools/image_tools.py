"""
Image Generation Tools — Generate images locally using lightweight diffusion models.
Optimized for low-resource hardware (CPU/MX GPU).
"""

import os
import time
from pathlib import Path
from typing import Optional

import structlog

from backend.config import IMAGE_OUTPUT_DIR

logger = structlog.get_logger(__name__)

# Lazy-loaded pipeline
_pipeline = None


def _get_pipeline():
    """
    Lazily load the image generation pipeline.
    Uses SDXL-Turbo for fast generation on limited hardware.
    """
    global _pipeline

    if _pipeline is None:
        logger.info("loading_image_model", model="stabilityai/sdxl-turbo")

        try:
            import torch
            from diffusers import AutoPipelineForText2Image

            # Determine device
            if torch.cuda.is_available():
                device = "cuda"
                dtype = torch.float16
            else:
                device = "cpu"
                dtype = torch.float32

            _pipeline = AutoPipelineForText2Image.from_pretrained(
                "stabilityai/sdxl-turbo",
                torch_dtype=dtype,
                variant="fp16" if device == "cuda" else None,
            )
            _pipeline = _pipeline.to(device)

            # Enable memory optimizations
            if device == "cuda":
                _pipeline.enable_attention_slicing()

            logger.info("image_model_loaded", device=device)

        except ImportError:
            logger.warning("diffusers_not_installed")
            raise RuntimeError(
                "Image generation requires 'diffusers' and 'torch'. "
                "Install with: pip install diffusers torch transformers accelerate"
            )

    return _pipeline


def generate_image(
    prompt: str,
    width: int = 512,
    height: int = 512,
    steps: int = 4,
    guidance_scale: float = 0.0,
) -> dict:
    """
    Generate an image from a text prompt.
    Uses SDXL-Turbo for fast generation (1-4 steps).

    Args:
        prompt: Text description of the image
        width: Image width (default 512)
        height: Image height (default 512)
        steps: Number of inference steps (default 4, max 8 for turbo)
        guidance_scale: Guidance scale (0.0 for turbo model)
    """
    logger.info("generating_image", prompt=prompt[:100], steps=steps)

    start = time.time()
    pipe = _get_pipeline()

    # Clamp parameters for safety
    width = min(max(width, 256), 1024)
    height = min(max(height, 256), 1024)
    steps = min(max(steps, 1), 8)

    # Generate image
    result = pipe(
        prompt=prompt,
        width=width,
        height=height,
        num_inference_steps=steps,
        guidance_scale=guidance_scale,
    )

    image = result.images[0]

    # Save image
    IMAGE_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = int(time.time())
    # Create safe filename from prompt
    safe_name = "".join(c if c.isalnum() or c in " -_" else "" for c in prompt[:40])
    safe_name = safe_name.strip().replace(" ", "_").lower()
    filename = f"{safe_name}_{timestamp}.png"
    filepath = str(IMAGE_OUTPUT_DIR / filename)

    image.save(filepath, "PNG")

    elapsed = time.time() - start
    size = os.path.getsize(filepath)

    logger.info(
        "image_generated",
        path=filepath,
        elapsed_s=round(elapsed, 1),
        size=size,
    )

    return {
        "status": "generated",
        "path": filepath,
        "prompt": prompt,
        "width": width,
        "height": height,
        "steps": steps,
        "generation_time_s": round(elapsed, 1),
        "size_bytes": size,
    }


def save_image(path: str, source_path: Optional[str] = None) -> dict:
    """
    Save/copy an image to a specified path.
    """
    from PIL import Image
    import shutil

    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)

    if source_path:
        if not Path(source_path).exists():
            raise FileNotFoundError(f"Source image not found: {source_path}")
        shutil.copy2(source_path, target)
    else:
        raise ValueError("source_path is required for save_image")

    size = target.stat().st_size
    logger.info("image_saved", path=str(target), size=size)

    return {
        "status": "saved",
        "path": str(target),
        "size_bytes": size,
    }


def register_image_tools(registry):
    """Register all image tools with the tool registry."""
    registry.register(
        name="generate_image",
        handler=generate_image,
        description="Generate an image from a text prompt using AI",
        parameters={
            "prompt": "string (image description)",
            "width": "int (default 512)",
            "height": "int (default 512)",
            "steps": "int (1-8, default 4)",
        },
    )
    registry.register(
        name="save_image",
        handler=save_image,
        description="Save/copy an image to a path",
        parameters={
            "path": "string (destination path)",
            "source_path": "string (source image path)",
        },
    )
