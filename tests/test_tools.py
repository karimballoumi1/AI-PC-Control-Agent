"""
Tool Tests — Tests for file, system, and other tool implementations.
"""

import pytest
import os
import tempfile
from pathlib import Path

from backend.tools.file_tools import create_file, read_file, edit_file, list_directory
from backend.config import WORKSPACE_DIR


class TestFileTools:
    """Tests for file system tools."""

    @pytest.fixture
    def test_dir(self, tmp_path):
        """Create a temporary test directory."""
        return str(tmp_path)

    @pytest.mark.asyncio
    async def test_create_file(self, test_dir):
        path = os.path.join(test_dir, "test_create.txt")
        result = await create_file(path, "Hello, World!")
        assert result["status"] == "created"
        assert os.path.exists(path)

    @pytest.mark.asyncio
    async def test_read_file(self, test_dir):
        path = os.path.join(test_dir, "test_read.txt")
        with open(path, "w") as f:
            f.write("Test content")
        
        result = await read_file(path)
        assert result["status"] == "read"
        assert result["content"] == "Test content"

    @pytest.mark.asyncio
    async def test_read_nonexistent_file(self, test_dir):
        path = os.path.join(test_dir, "nonexistent.txt")
        with pytest.raises(FileNotFoundError):
            await read_file(path)

    @pytest.mark.asyncio
    async def test_edit_file(self, test_dir):
        path = os.path.join(test_dir, "test_edit.txt")
        with open(path, "w") as f:
            f.write("Original")

        result = await edit_file(path, "Updated")
        assert result["status"] == "edited"

        with open(path) as f:
            assert f.read() == "Updated"

    def test_list_directory(self, test_dir):
        # Create some test files
        Path(os.path.join(test_dir, "file1.txt")).touch()
        Path(os.path.join(test_dir, "file2.py")).touch()
        os.makedirs(os.path.join(test_dir, "subdir"))

        result = list_directory(test_dir)
        assert result["status"] == "listed"
        assert result["total"] == 3

    def test_list_nonexistent_directory(self):
        with pytest.raises(FileNotFoundError):
            list_directory("/nonexistent/path")


class TestToolRegistry:
    """Test the tool registry."""

    def test_register_and_execute(self):
        from backend.tools.registry import ToolRegistry

        registry = ToolRegistry()

        def hello(name: str) -> str:
            return f"Hello, {name}!"

        registry.register("hello", hello, "Say hello")
        assert registry.get_tool("hello") is not None

    def test_list_tools(self):
        from backend.tools.registry import ToolRegistry

        registry = ToolRegistry()
        registry.register("tool1", lambda: None, "Tool 1")
        registry.register("tool2", lambda: None, "Tool 2")

        tools = registry.list_tools()
        assert len(tools) == 2

    def test_unknown_tool(self):
        from backend.tools.registry import ToolRegistry
        registry = ToolRegistry()
        assert registry.get_tool("nonexistent") is None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
