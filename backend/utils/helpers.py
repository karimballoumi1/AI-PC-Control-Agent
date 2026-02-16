"""
Utility helpers — Common functions used across the application.
"""

import uuid
import hashlib
from datetime import datetime


def generate_id() -> str:
    """Generate a unique ID."""
    return str(uuid.uuid4())


def get_timestamp() -> str:
    """Get current UTC timestamp in ISO format."""
    return datetime.utcnow().isoformat()


def truncate(text: str, max_length: int = 500) -> str:
    """Truncate text with ellipsis."""
    if len(text) <= max_length:
        return text
    return text[:max_length] + "..."


def safe_filename(name: str) -> str:
    """Convert a string to a safe filename."""
    safe = "".join(c if c.isalnum() or c in " -_." else "" for c in name)
    return safe.strip().replace(" ", "_").lower()[:100]


def hash_content(content: str) -> str:
    """Generate MD5 hash of content."""
    return hashlib.md5(content.encode()).hexdigest()
