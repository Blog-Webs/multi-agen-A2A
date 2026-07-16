"""AgentVerse — tools package with tool registry."""
from __future__ import annotations
from typing import Dict
from tools.base import BaseTool


_TOOL_REGISTRY: Dict[str, BaseTool] = {}


def register_tool(tool: BaseTool) -> None:
    _TOOL_REGISTRY[tool.name] = tool


def get_tool(name: str) -> BaseTool | None:
    _load_all()
    return _TOOL_REGISTRY.get(name)


def get_all_tools() -> Dict[str, BaseTool]:
    _load_all()
    return dict(_TOOL_REGISTRY)


def _load_all() -> None:
    if _TOOL_REGISTRY:
        return
    from tools.search import GoogleSearchTool, DuckDuckGoSearchTool, CalculatorTool, WeatherTool
    from tools.browser import BrowserTool
    from tools.filesystem import FileWriteTool, FileReadTool, FileListTool, PDFReaderTool, PythonExecutorTool
    from tools.image_gen import ImageGenerationTool, EmailTool, CalendarTool

    for tool in [
        GoogleSearchTool(), DuckDuckGoSearchTool(), CalculatorTool(), WeatherTool(),
        BrowserTool(),
        FileWriteTool(), FileReadTool(), FileListTool(), PDFReaderTool(), PythonExecutorTool(),
        ImageGenerationTool(), EmailTool(), CalendarTool(),
    ]:
        register_tool(tool)
