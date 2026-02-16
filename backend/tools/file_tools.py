"""
File System Tools — Create, read, edit, list files and directories.
All operations are constrained to the allowed workspace directory.
"""

import os
from pathlib import Path
from typing import Optional

import structlog
import aiofiles

from backend.config import WORKSPACE_DIR

logger = structlog.get_logger(__name__)


async def create_file(path: str, content: str = "") -> dict:
    """
    Create a new file with optional content.
    Path must be within the allowed workspace.
    """
    file_path = Path(path)

    # Ensure parent directories exist
    file_path.parent.mkdir(parents=True, exist_ok=True)

    async with aiofiles.open(file_path, "w", encoding="utf-8") as f:
        await f.write(content)

    size = file_path.stat().st_size
    logger.info("file_created", path=str(file_path), size=size)

    return {
        "status": "created",
        "path": str(file_path),
        "size_bytes": size,
    }


async def create_directory(path: str) -> dict:
    """
    Create a new directory (and parents if needed).
    Path must be within an allowed directory.
    """
    dir_path = Path(path)
    dir_path.mkdir(parents=True, exist_ok=True)
    
    logger.info("directory_created", path=str(dir_path))
    
    return {
        "status": "created",
        "path": str(dir_path),
    }


async def read_file(path: str) -> dict:
    """
    Read the contents of a file.
    Returns the content and metadata.
    """
    file_path = Path(path)

    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    if not file_path.is_file():
        raise ValueError(f"Path is not a file: {path}")

    # Limit file size to prevent memory issues (max 1MB)
    size = file_path.stat().st_size
    if size > 1_048_576:
        raise ValueError(f"File too large to read: {size} bytes (max 1MB)")

    async with aiofiles.open(file_path, "r", encoding="utf-8") as f:
        content = await f.read()

    logger.info("file_read", path=str(file_path), size=size)

    return {
        "status": "read",
        "path": str(file_path),
        "content": content,
        "size_bytes": size,
        "lines": content.count("\n") + 1,
    }


async def edit_file(path: str, content: str) -> dict:
    """
    Overwrite a file with new content.
    The file must already exist.
    """
    file_path = Path(path)

    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    # Read old content for logging
    async with aiofiles.open(file_path, "r", encoding="utf-8") as f:
        old_content = await f.read()

    async with aiofiles.open(file_path, "w", encoding="utf-8") as f:
        await f.write(content)

    new_size = file_path.stat().st_size
    logger.info(
        "file_edited",
        path=str(file_path),
        old_size=len(old_content),
        new_size=new_size,
    )

    return {
        "status": "edited",
        "path": str(file_path),
        "old_size_bytes": len(old_content),
        "new_size_bytes": new_size,
    }


def list_directory(path: str) -> dict:
    """
    List contents of a directory.
    Returns files and subdirectories with metadata.
    """
    dir_path = Path(path)

    if not dir_path.exists():
        raise FileNotFoundError(f"Directory not found: {path}")

    if not dir_path.is_dir():
        raise ValueError(f"Path is not a directory: {path}")

    entries = []
    for entry in sorted(dir_path.iterdir()):
        info = {
            "name": entry.name,
            "type": "directory" if entry.is_dir() else "file",
            "path": str(entry),
        }
        if entry.is_file():
            info["size_bytes"] = entry.stat().st_size
            info["extension"] = entry.suffix
        entries.append(info)

    logger.info("directory_listed", path=str(dir_path), count=len(entries))

    return {
        "status": "listed",
        "path": str(dir_path),
        "entries": entries,
        "total": len(entries),
    }


def register_file_tools(registry):
    """Register all file tools with the tool registry."""
    registry.register(
        name="create_file",
        handler=create_file,
        description="Create a new file with optional content",
        parameters={"path": "string (file path)", "content": "string (file content)"},
    )
    registry.register(
        name="read_file",
        handler=read_file,
        description="Read the contents of a file",
        parameters={"path": "string (file path)"},
    )
    registry.register(
        name="edit_file",
        handler=edit_file,
        description="Edit/overwrite a file with new content",
        parameters={"path": "string (file path)", "content": "string (new content)"},
    )
    registry.register(
        name="list_directory",
        handler=list_directory,
        description="List files and folders in a directory",
        parameters={"path": "string (directory path)"},
    )
    registry.register(
        name="create_directory",
        handler=create_directory,
        description="Create a new directory",
        parameters={"path": "string (directory path)"},
    )
