"""
AgentVerse — Web Browser Tool using Playwright
"""
from __future__ import annotations

from typing import Any

from tools.base import BaseTool, ToolOutput
from core.logging import get_logger

log = get_logger(__name__)


class BrowserTool(BaseTool):
    name = "web_browser"
    description = "Visit a URL, extract text content and links from a webpage. Handles JavaScript-rendered pages."
    category = "research"

    async def execute(self, url: str, extract_links: bool = False, screenshot: bool = False, **kwargs: Any) -> ToolOutput:
        try:
            from playwright.async_api import async_playwright

            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                page = await browser.new_page()
                await page.goto(url, wait_until="networkidle", timeout=30000)

                title = await page.title()
                content = await page.inner_text("body")
                # Trim to reasonable size
                content = content[:8000] if len(content) > 8000 else content

                result: dict[str, Any] = {"url": url, "title": title, "content": content}

                if extract_links:
                    links = await page.eval_on_selector_all("a[href]", "els => els.map(e => ({text: e.innerText, href: e.href}))")
                    result["links"] = links[:50]  # cap at 50

                if screenshot:
                    screenshot_bytes = await page.screenshot(type="png")
                    import base64
                    result["screenshot_b64"] = base64.b64encode(screenshot_bytes).decode()

                await browser.close()
                return ToolOutput(success=True, result=result)

        except ImportError:
            # Playwright not installed — try with httpx + beautifulsoup
            return await self._fallback_fetch(url)
        except Exception as e:
            log.error("Browser tool failed", url=url, error=str(e))
            return ToolOutput(success=False, error=str(e))

    async def _fallback_fetch(self, url: str) -> ToolOutput:
        """Lightweight fallback using httpx + BeautifulSoup."""
        import httpx
        from bs4 import BeautifulSoup

        async with httpx.AsyncClient(follow_redirects=True, timeout=15) as client:
            response = await client.get(url, headers={"User-Agent": "AgentVerse/1.0"})
            soup = BeautifulSoup(response.text, "html.parser")

            # Remove scripts and styles
            for tag in soup(["script", "style", "nav", "footer"]):
                tag.decompose()

            content = soup.get_text(separator="\n", strip=True)[:8000]
            title = soup.title.string if soup.title else ""
            return ToolOutput(success=True, result={"url": url, "title": title, "content": content})

    def _parameters_schema(self):
        return {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "URL to visit"},
                "extract_links": {"type": "boolean", "default": False},
                "screenshot": {"type": "boolean", "default": False},
            },
            "required": ["url"],
        }
