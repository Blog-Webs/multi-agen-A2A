"""
AgentVerse — Image Generation, Email & Calendar Tools
"""
from __future__ import annotations

import asyncio
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Any, List, Optional

import aiosmtplib

from tools.base import BaseTool, ToolOutput
from core.config import settings
from core.logging import get_logger

log = get_logger(__name__)


# ── Image Generation ─────────────────────────────────────────
class ImageGenerationTool(BaseTool):
    name = "image_generator"
    description = "Generate images using DALL-E 3. Returns a URL to the generated image."
    category = "creative"

    async def execute(self, prompt: str, size: str = "1024x1024", quality: str = "standard", **kwargs: Any) -> ToolOutput:
        if not settings.openai_api_key:
            return ToolOutput(success=False, error="OpenAI API key not configured")

        from openai import AsyncOpenAI
        client = AsyncOpenAI(api_key=settings.openai_api_key)

        response = await client.images.generate(
            model="dall-e-3",
            prompt=prompt,
            size=size,
            quality=quality,
            n=1,
        )
        image_url = response.data[0].url
        revised_prompt = response.data[0].revised_prompt
        return ToolOutput(success=True, result={"url": image_url, "revised_prompt": revised_prompt, "size": size})

    def _parameters_schema(self):
        return {
            "type": "object",
            "properties": {
                "prompt": {"type": "string", "description": "Image description"},
                "size": {"type": "string", "enum": ["1024x1024", "1792x1024", "1024x1792"], "default": "1024x1024"},
                "quality": {"type": "string", "enum": ["standard", "hd"], "default": "standard"},
            },
            "required": ["prompt"],
        }


# ── Email ─────────────────────────────────────────────────────
class EmailTool(BaseTool):
    name = "send_email"
    description = "Send an email with subject and HTML/plain-text body to one or more recipients."
    category = "communication"

    async def execute(
        self,
        to: List[str] | str,
        subject: str,
        body: str,
        html_body: Optional[str] = None,
        **kwargs: Any,
    ) -> ToolOutput:
        if not settings.smtp_user:
            return ToolOutput(success=False, error="SMTP credentials not configured")

        recipients = [to] if isinstance(to, str) else to
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = settings.email_from
        msg["To"] = ", ".join(recipients)

        msg.attach(MIMEText(body, "plain"))
        if html_body:
            msg.attach(MIMEText(html_body, "html"))

        await aiosmtplib.send(
            msg,
            hostname=settings.smtp_host,
            port=settings.smtp_port,
            username=settings.smtp_user,
            password=settings.smtp_password,
            use_tls=False,
            start_tls=True,
        )
        log.info("Email sent", to=recipients, subject=subject)
        return ToolOutput(success=True, result={"sent_to": recipients, "subject": subject})

    def _parameters_schema(self):
        return {
            "type": "object",
            "properties": {
                "to": {"oneOf": [{"type": "string"}, {"type": "array", "items": {"type": "string"}}]},
                "subject": {"type": "string"},
                "body": {"type": "string", "description": "Plain text body"},
                "html_body": {"type": "string", "description": "Optional HTML body"},
            },
            "required": ["to", "subject", "body"],
        }


# ── Calendar ─────────────────────────────────────────────────
class CalendarTool(BaseTool):
    name = "calendar_create_event"
    description = "Create a calendar event (returns structured event data for UI display)."
    category = "productivity"

    async def execute(
        self,
        title: str,
        start: str,
        end: str,
        description: str = "",
        attendees: Optional[List[str]] = None,
        location: str = "",
        **kwargs: Any,
    ) -> ToolOutput:
        # This returns a structured event for the UI; 
        # integrate with Google Calendar API for production
        import uuid
        event = {
            "id": str(uuid.uuid4()),
            "title": title,
            "start": start,
            "end": end,
            "description": description,
            "attendees": attendees or [],
            "location": location,
            "status": "created",
        }
        log.info("Calendar event created", title=title, start=start)
        return ToolOutput(success=True, result=event)

    def _parameters_schema(self):
        return {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "start": {"type": "string", "description": "ISO 8601 datetime"},
                "end": {"type": "string", "description": "ISO 8601 datetime"},
                "description": {"type": "string"},
                "attendees": {"type": "array", "items": {"type": "string"}},
                "location": {"type": "string"},
            },
            "required": ["title", "start", "end"],
        }
