"""
Screen Tools — Screen capture and OCR text extraction.
Uses mss for fast screenshots and pytesseract for OCR.
"""

import os
import time
from pathlib import Path
from typing import Optional

import structlog
from PIL import Image

from backend.config import WORKSPACE_DIR

logger = structlog.get_logger(__name__)


def capture_screen(monitor: int = 0) -> dict:
    """
    Capture the current screen.
    Args:
        monitor: Monitor index (0 = all monitors, 1 = primary, etc.)
    Returns:
        Path to saved screenshot and metadata.
    """
    import mss

    screenshots_dir = WORKSPACE_DIR / "screenshots"
    screenshots_dir.mkdir(parents=True, exist_ok=True)

    timestamp = int(time.time())
    filename = f"screen_{timestamp}.png"
    filepath = str(screenshots_dir / filename)

    with mss.mss() as sct:
        monitors = sct.monitors
        if monitor >= len(monitors):
            monitor = 0  # Fallback to all monitors

        screenshot = sct.grab(monitors[monitor])

        # Save using Pillow
        img = Image.frombytes("RGB", screenshot.size, screenshot.bgra, "raw", "BGRX")
        img.save(filepath, "PNG")

    size = os.path.getsize(filepath)
    logger.info("screen_captured", path=filepath, size=size)

    return {
        "status": "captured",
        "path": filepath,
        "width": screenshot.width,
        "height": screenshot.height,
        "size_bytes": size,
    }


def extract_text_from_screen(image_path: Optional[str] = None) -> dict:
    """
    Extract text from the screen using OCR.
    If no image_path is provided, captures the screen first.
    """
    import pytesseract

    # Capture screen if no image provided
    if not image_path:
        capture_result = capture_screen()
        image_path = capture_result["path"]

    if not Path(image_path).exists():
        raise FileNotFoundError(f"Image not found: {image_path}")

    logger.info("extracting_text", image_path=image_path)

    # Open and preprocess image for better OCR
    img = Image.open(image_path)

    # Convert to grayscale for better OCR accuracy
    img_gray = img.convert("L")

    # Run OCR
    text = pytesseract.image_to_string(img_gray)

    # Also get structured data (bounding boxes)
    data = pytesseract.image_to_data(img_gray, output_type=pytesseract.Output.DICT)

    # Extract significant text blocks (filter noise)
    words = [
        w for w, conf in zip(data["text"], data["conf"])
        if w.strip() and int(conf) > 30  # Confidence threshold
    ]

    cleaned_text = text.strip()

    logger.info(
        "text_extracted",
        image_path=image_path,
        text_length=len(cleaned_text),
        word_count=len(words),
    )

    return {
        "status": "extracted",
        "image_path": image_path,
        "text": cleaned_text,
        "word_count": len(words),
        "confidence_words": words[:100],  # First 100 high-confidence words
    }


def register_screen_tools(registry):
    """Register all screen tools with the tool registry."""
    registry.register(
        name="capture_screen",
        handler=capture_screen,
        description="Capture the current screen and save as image",
        parameters={"monitor": "int (monitor index, 0=all, 1=primary)"},
    )
    registry.register(
        name="extract_text_from_screen",
        handler=extract_text_from_screen,
        description="Extract text from screen using OCR",
        parameters={"image_path": "string (optional, path to image file)"},
    )
