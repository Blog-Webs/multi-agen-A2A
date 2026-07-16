"""
AgentVerse — Search, Calculator & Weather Tools
"""
from __future__ import annotations

import os
from typing import Any, List, Optional

import httpx

from tools.base import BaseTool, ToolOutput
from core.config import settings
from core.logging import get_logger

log = get_logger(__name__)


class GoogleSearchTool(BaseTool):
    name = "google_search"
    description = "Search the web using Google Custom Search API. Returns a list of results with titles, snippets, and URLs."
    category = "research"

    async def execute(self, query: str, num_results: int = 5, **kwargs: Any) -> ToolOutput:
        if not settings.google_search_api_key:
            # Fallback to DuckDuckGo
            return await DuckDuckGoSearchTool().execute(query=query, num_results=num_results)

        async with httpx.AsyncClient() as client:
            response = await client.get(
                "https://www.googleapis.com/customsearch/v1",
                params={
                    "key": settings.google_search_api_key,
                    "cx": settings.google_search_cx,
                    "q": query,
                    "num": min(num_results, 10),
                },
                timeout=15,
            )
            response.raise_for_status()
            data = response.json()

        results = [
            {"title": item.get("title"), "snippet": item.get("snippet"), "url": item.get("link")}
            for item in data.get("items", [])
        ]
        return ToolOutput(success=True, result=results, metadata={"query": query, "total": len(results)})

    def _parameters_schema(self):
        return {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query"},
                "num_results": {"type": "integer", "default": 5, "description": "Number of results"},
            },
            "required": ["query"],
        }


class DuckDuckGoSearchTool(BaseTool):
    name = "duckduckgo_search"
    description = "Search the web using DuckDuckGo (no API key required)."
    category = "research"

    async def execute(self, query: str, num_results: int = 5, **kwargs: Any) -> ToolOutput:
        try:
            from duckduckgo_search import DDGS
            with DDGS() as ddgs:
                results = list(ddgs.text(query, max_results=num_results))
            formatted = [
                {"title": r.get("title"), "snippet": r.get("body"), "url": r.get("href")}
                for r in results
            ]
            return ToolOutput(success=True, result=formatted, metadata={"query": query})
        except Exception as e:
            return ToolOutput(success=False, error=str(e))

    def _parameters_schema(self):
        return {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "num_results": {"type": "integer", "default": 5},
            },
            "required": ["query"],
        }


class CalculatorTool(BaseTool):
    name = "calculator"
    description = "Evaluate mathematical expressions safely. Supports basic arithmetic, functions like sqrt, pow, abs."
    category = "utility"

    async def execute(self, expression: str, **kwargs: Any) -> ToolOutput:
        import ast, math

        safe_globals = {
            "__builtins__": {},
            "abs": abs, "round": round, "min": min, "max": max,
            "sqrt": math.sqrt, "pow": math.pow, "log": math.log,
            "log10": math.log10, "sin": math.sin, "cos": math.cos,
            "tan": math.tan, "pi": math.pi, "e": math.e,
            "floor": math.floor, "ceil": math.ceil,
        }
        try:
            result = eval(compile(ast.parse(expression, mode="eval"), "<string>", "eval"), safe_globals)
            return ToolOutput(success=True, result=result, metadata={"expression": expression})
        except Exception as e:
            return ToolOutput(success=False, error=f"Could not evaluate '{expression}': {e}")

    def _parameters_schema(self):
        return {
            "type": "object",
            "properties": {"expression": {"type": "string", "description": "Math expression e.g. 'sqrt(16) + 2 * 3'"}},
            "required": ["expression"],
        }


class WeatherTool(BaseTool):
    name = "weather"
    description = "Get current weather conditions for any city."
    category = "utility"

    async def execute(self, city: str, units: str = "metric", **kwargs: Any) -> ToolOutput:
        if not settings.openweathermap_api_key:
            return ToolOutput(success=False, error="OpenWeatherMap API key not configured")

        async with httpx.AsyncClient() as client:
            response = await client.get(
                "https://api.openweathermap.org/data/2.5/weather",
                params={"q": city, "appid": settings.openweathermap_api_key, "units": units},
                timeout=10,
            )
            response.raise_for_status()
            data = response.json()

        return ToolOutput(success=True, result={
            "city": data["name"],
            "country": data["sys"]["country"],
            "temperature": data["main"]["temp"],
            "feels_like": data["main"]["feels_like"],
            "humidity": data["main"]["humidity"],
            "description": data["weather"][0]["description"],
            "wind_speed": data["wind"]["speed"],
            "units": units,
        })

    def _parameters_schema(self):
        return {
            "type": "object",
            "properties": {
                "city": {"type": "string"},
                "units": {"type": "string", "enum": ["metric", "imperial", "standard"], "default": "metric"},
            },
            "required": ["city"],
        }
