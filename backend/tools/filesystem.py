"""
AgentVerse — File System & PDF Reader Tools
"""
from __future__ import annotations

import os
import uuid
from pathlib import Path
from typing import Any

import aiofiles

from tools.base import BaseTool, ToolOutput
from core.config import settings
from core.logging import get_logger

log = get_logger(__name__)

UPLOAD_DIR = Path(settings.upload_dir)
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


class FileWriteTool(BaseTool):
    name = "file_write"
    description = "Write text content to a file in the uploads directory."
    category = "filesystem"

    async def execute(self, filename: str, content: str, mode: str = "w", **kwargs: Any) -> ToolOutput:
        safe_name = Path(filename).name  # Prevent path traversal
        path = UPLOAD_DIR / safe_name
        async with aiofiles.open(path, mode=mode, encoding="utf-8") as f:
            await f.write(content)
        return ToolOutput(success=True, result={"path": str(path), "size_bytes": len(content.encode())})

    def _parameters_schema(self):
        return {
            "type": "object",
            "properties": {
                "filename": {"type": "string"},
                "content": {"type": "string"},
                "mode": {"type": "string", "enum": ["w", "a"], "default": "w"},
            },
            "required": ["filename", "content"],
        }


class FileReadTool(BaseTool):
    name = "file_read"
    description = "Read the content of a file from the uploads directory."
    category = "filesystem"

    async def execute(self, filename: str, **kwargs: Any) -> ToolOutput:
        safe_name = Path(filename).name
        path = UPLOAD_DIR / safe_name
        if not path.exists():
            return ToolOutput(success=False, error=f"File '{safe_name}' not found")
        async with aiofiles.open(path, "r", encoding="utf-8", errors="replace") as f:
            content = await f.read()
        return ToolOutput(success=True, result={"filename": safe_name, "content": content[:50000], "size_bytes": path.stat().st_size})

    def _parameters_schema(self):
        return {
            "type": "object",
            "properties": {"filename": {"type": "string"}},
            "required": ["filename"],
        }


class FileListTool(BaseTool):
    name = "file_list"
    description = "List all files in the uploads directory."
    category = "filesystem"

    async def execute(self, **kwargs: Any) -> ToolOutput:
        files = [
            {"name": f.name, "size_bytes": f.stat().st_size, "suffix": f.suffix}
            for f in UPLOAD_DIR.iterdir() if f.is_file()
        ]
        return ToolOutput(success=True, result=files)


class PDFReaderTool(BaseTool):
    name = "pdf_reader"
    description = "Extract text content from a PDF file."
    category = "filesystem"

    async def execute(self, filename: str, max_pages: int = 20, **kwargs: Any) -> ToolOutput:
        safe_name = Path(filename).name
        path = UPLOAD_DIR / safe_name
        if not path.exists():
            return ToolOutput(success=False, error=f"File '{safe_name}' not found")

        try:
            from pypdf import PdfReader
            reader = PdfReader(str(path))
            pages = reader.pages[:max_pages]
            text = "\n\n".join(p.extract_text() or "" for p in pages)
            return ToolOutput(success=True, result={
                "filename": safe_name,
                "num_pages": len(reader.pages),
                "text": text[:50000],
            })
        except Exception as e:
            return ToolOutput(success=False, error=str(e))

    def _parameters_schema(self):
        return {
            "type": "object",
            "properties": {
                "filename": {"type": "string"},
                "max_pages": {"type": "integer", "default": 20},
            },
            "required": ["filename"],
        }


class PythonExecutorTool(BaseTool):
    name = "python_exec"
    description = "Execute Python code safely in an isolated subprocess and return stdout/stderr."
    category = "code"

    async def execute(self, code: str, timeout: int = 30, **kwargs: Any) -> ToolOutput:
        import asyncio, tempfile

        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            f.write(code)
            tmp_path = f.name

        try:
            proc = await asyncio.create_subprocess_exec(
                "python", tmp_path,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            try:
                stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
            except asyncio.TimeoutError:
                proc.kill()
                return ToolOutput(success=False, error=f"Execution timed out after {timeout}s")

            return ToolOutput(
                success=proc.returncode == 0,
                result={"stdout": stdout.decode()[:10000], "stderr": stderr.decode()[:5000], "returncode": proc.returncode},
            )
        finally:
            os.unlink(tmp_path)

    def _parameters_schema(self):
        return {
            "type": "object",
            "properties": {
                "code": {"type": "string", "description": "Python code to execute"},
                "timeout": {"type": "integer", "default": 30},
            },
            "required": ["code"],
        }
