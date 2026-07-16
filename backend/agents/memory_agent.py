"""
AgentVerse — Specialized Agents:
Memory, Tool, Browser, File, Image, Presentation, Email, Calendar
"""
from __future__ import annotations

import json
from typing import Any, Dict, List

from agents.base import BaseAgent
from models.agent import AgentType, AgentStatus
from models.memory import AgentContext
from models.task import Task, TaskResult, TaskStatus


# ── Memory Agent ──────────────────────────────────────────────
class MemoryAgent(BaseAgent):
    agent_type = AgentType.MEMORY
    system_prompt = """You are the Memory Agent. You manage knowledge retrieval and storage.
Search semantic memory for relevant past context.
Summarize and store important information for future reference.
Retrieve the most relevant memories for the current task."""
    capabilities = ["semantic_search", "memory_storage", "context_retrieval", "knowledge_management"]
    default_tools = []

    async def execute(self, task: Task, context: AgentContext | None = None) -> TaskResult:
        self._set_status(AgentStatus.RUNNING)
        operation = task.inputs.get("operation", "retrieve")
        query = task.inputs.get("query", task.description)

        result_data: Dict[str, Any] = {}

        if operation == "retrieve" and context:
            memories = [
                {"content": m.entry.content, "score": m.score}
                for m in (context.semantic_memories or [])
            ]
            result_data = {"memories": memories, "count": len(memories)}
        elif operation == "summarize":
            messages = self.build_messages(
                f"Summarize the following for long-term storage:\n{query}"
            )
            summary = await self.chat(messages, temperature=0.3)
            result_data = {"summary": summary}
        else:
            result_data = {"message": f"Memory operation '{operation}' logged"}

        self._set_status(AgentStatus.COMPLETED)
        return self._make_result(task, output=result_data)


# ── Tool Agent ────────────────────────────────────────────────
class ToolAgent(BaseAgent):
    agent_type = AgentType.TOOL
    system_prompt = """You are the Tool Agent. You execute utility tools and aggregate their results.
Use available tools to answer requests.
Return structured results with clear formatting."""
    capabilities = ["tool_execution", "data_retrieval", "calculation", "utility"]
    default_tools = ["calculator", "weather", "google_search", "duckduckgo_search"]

    async def execute(self, task: Task, context: AgentContext | None = None) -> TaskResult:
        self._set_status(AgentStatus.RUNNING)
        tool_name = task.inputs.get("tool")
        tool_inputs = task.inputs.get("inputs", {})

        if tool_name:
            result = await self.use_tool(tool_name, **tool_inputs)
            self._set_status(AgentStatus.COMPLETED)
            return self._make_result(task, output={"tool": tool_name, "result": result})

        # Let LLM decide which tool to use
        messages = self.build_messages(task.description)
        response = await self.chat(messages, temperature=0.3, tools=self.get_tool_schemas())
        self._set_status(AgentStatus.COMPLETED)
        return self._make_result(task, output={"content": response})


# ── Browser Agent ─────────────────────────────────────────────
class BrowserAgent(BaseAgent):
    agent_type = AgentType.BROWSER
    system_prompt = """You are the Browser Agent. You visit web pages and extract meaningful information.
Navigate to URLs provided.
Extract relevant content and structure it clearly.
Summarize page content focusing on what's relevant to the task."""
    capabilities = ["web_navigation", "content_extraction", "page_analysis", "screenshot"]
    default_tools = ["web_browser", "duckduckgo_search"]

    async def execute(self, task: Task, context: AgentContext | None = None) -> TaskResult:
        self._set_status(AgentStatus.RUNNING)
        url = task.inputs.get("url")

        if url:
            page_data = await self.use_tool("web_browser", url=url, extract_links=task.inputs.get("extract_links", False))
            if isinstance(page_data, dict) and page_data.get("content"):
                # Summarize the page content
                messages = self.build_messages(
                    f"Task: {task.description}\n\nPage content from {url}:\n{str(page_data.get('content', ''))[:4000]}"
                )
                summary = await self.chat(messages, temperature=0.3)
                result_data = {**page_data, "summary": summary}
            else:
                result_data = page_data or {}
        else:
            # Search and browse
            search = await self.use_tool("duckduckgo_search", query=task.description, num_results=3)
            result_data = {"search_results": search}

        self._set_status(AgentStatus.COMPLETED)
        return self._make_result(task, output=result_data)


# ── File Agent ────────────────────────────────────────────────
class FileAgent(BaseAgent):
    agent_type = AgentType.FILE
    system_prompt = """You are the File Agent. You read, write, and process files.
Read files when asked to analyze their content.
Write files with properly formatted content.
Extract text from PDFs and other documents."""
    capabilities = ["file_read", "file_write", "pdf_extraction", "document_processing"]
    default_tools = ["file_read", "file_write", "file_list", "pdf_reader"]

    async def execute(self, task: Task, context: AgentContext | None = None) -> TaskResult:
        self._set_status(AgentStatus.RUNNING)
        operation = task.inputs.get("operation", "read")
        filename = task.inputs.get("filename", "")

        if operation == "read":
            suffix = filename.lower().split(".")[-1] if "." in filename else ""
            if suffix == "pdf":
                result = await self.use_tool("pdf_reader", filename=filename)
            else:
                result = await self.use_tool("file_read", filename=filename)
        elif operation == "write":
            content = task.inputs.get("content", "")
            result = await self.use_tool("file_write", filename=filename, content=content)
        elif operation == "list":
            result = await self.use_tool("file_list")
        else:
            result = {"error": f"Unknown file operation: {operation}"}

        self._set_status(AgentStatus.COMPLETED)
        return self._make_result(task, output={"operation": operation, "result": result})


# ── Image Agent ───────────────────────────────────────────────
class ImageAgent(BaseAgent):
    agent_type = AgentType.IMAGE
    system_prompt = """You are the Image Generation Agent. You create stunning images using DALL-E 3.
Craft detailed, descriptive prompts for the best image quality.
Consider composition, lighting, style, and mood.
Generate images that perfectly match the user's intent."""
    capabilities = ["image_generation", "prompt_engineering", "visual_design"]
    default_tools = ["image_generator"]

    async def execute(self, task: Task, context: AgentContext | None = None) -> TaskResult:
        self._set_status(AgentStatus.RUNNING)
        # First, enhance the prompt
        messages = self.build_messages(
            f"Create an optimized DALL-E 3 image generation prompt for: {task.description}\n"
            f"Output ONLY the prompt, nothing else. Be detailed and vivid."
        )
        enhanced_prompt = await self.chat(messages, temperature=0.8, max_tokens=500)
        enhanced_prompt = enhanced_prompt.strip()

        # Generate image
        size = task.inputs.get("size", "1024x1024")
        quality = task.inputs.get("quality", "standard")
        result = await self.use_tool("image_generator", prompt=enhanced_prompt, size=size, quality=quality)

        self._set_status(AgentStatus.COMPLETED)
        artifacts = []
        if isinstance(result, dict) and result.get("url"):
            artifacts = [{"type": "image", "url": result["url"], "prompt": enhanced_prompt}]

        return self._make_result(
            task,
            output={"original_prompt": task.description, "enhanced_prompt": enhanced_prompt, "image": result},
            artifacts=artifacts,
        )


# ── Presentation Agent ────────────────────────────────────────
class PresentationAgent(BaseAgent):
    agent_type = AgentType.PRESENTATION
    system_prompt = """You are the Presentation Agent. You create professional PowerPoint presentations.
Structure content into clear, engaging slides.
Use compelling titles and bullet points.
Include speaker notes for each slide."""
    capabilities = ["presentation_creation", "slide_design", "content_structuring"]
    default_tools = ["file_write"]

    async def execute(self, task: Task, context: AgentContext | None = None) -> TaskResult:
        self._set_status(AgentStatus.RUNNING)
        research_content = task.inputs.get("research_output", "")
        written_content = task.inputs.get("writer_output", "")
        source_content = written_content or research_content or task.description

        # Generate slide structure
        messages = self.build_messages(
            f"""Create a complete PowerPoint presentation outline for: {task.description}
            
Content to use: {str(source_content)[:3000]}

Respond with JSON:
{{
  "title": "Presentation Title",
  "slides": [
    {{"slide_number": 1, "title": "Slide Title", "bullets": ["point1", "point2"], "notes": "speaker notes"}}
  ]
}}"""
        )
        outline_json = await self.chat(messages, temperature=0.5)

        # Build actual PPTX
        filename = await self._create_pptx(outline_json, task.description)

        self._set_status(AgentStatus.COMPLETED)
        artifacts = [{"type": "presentation", "filename": filename}] if filename else []
        return self._make_result(task, output={"outline": outline_json, "filename": filename}, artifacts=artifacts)

    async def _create_pptx(self, outline_json: str, title: str) -> str | None:
        try:
            import re, json as j
            from pptx import Presentation
            from pptx.util import Inches, Pt
            import io, base64
            from pathlib import Path
            from core.config import settings

            s, e = outline_json.find("{"), outline_json.rfind("}") + 1
            if s < 0: return None
            data = j.loads(outline_json[s:e])

            prs = Presentation()
            prs.slide_width = Inches(13.33)
            prs.slide_height = Inches(7.5)

            # Title slide
            slide_layout = prs.slide_layouts[0]
            slide = prs.slides.add_slide(slide_layout)
            slide.shapes.title.text = data.get("title", title)

            # Content slides
            for s_data in data.get("slides", []):
                layout = prs.slide_layouts[1]
                slide = prs.slides.add_slide(layout)
                slide.shapes.title.text = s_data.get("title", "")
                tf = slide.placeholders[1].text_frame
                tf.clear()
                for bullet in s_data.get("bullets", []):
                    p = tf.add_paragraph()
                    p.text = bullet
                    p.level = 0
                if s_data.get("notes"):
                    slide.notes_slide.notes_text_frame.text = s_data["notes"]

            upload_dir = Path(settings.upload_dir)
            upload_dir.mkdir(parents=True, exist_ok=True)
            filename = "presentation.pptx"
            prs.save(str(upload_dir / filename))
            return filename
        except Exception as e:
            self._log.error(f"PPTX creation failed: {e}")
            return None


# ── Email Agent ───────────────────────────────────────────────
class EmailAgent(BaseAgent):
    agent_type = AgentType.EMAIL
    system_prompt = """You are the Email Agent. You compose and send professional emails.
Draft clear, professional emails appropriate to context.
Be concise and action-oriented.
Format emails properly with subject, greeting, body, and signature."""
    capabilities = ["email_composition", "email_sending", "professional_communication"]
    default_tools = ["send_email"]

    async def execute(self, task: Task, context: AgentContext | None = None) -> TaskResult:
        self._set_status(AgentStatus.RUNNING)
        to = task.inputs.get("to", [])
        subject = task.inputs.get("subject", "")
        content_hint = task.inputs.get("content", task.description)

        # Draft the email
        messages = self.build_messages(
            f"Write a professional email.\nTo: {to}\nSubject: {subject}\nContent needed: {content_hint}\n\nWrite ONLY the email body, no headers."
        )
        body = await self.chat(messages, temperature=0.6, max_tokens=1000)

        # Send if configured
        if to:
            send_result = await self.use_tool("send_email", to=to, subject=subject or "Message from AgentVerse", body=body)
        else:
            send_result = {"status": "drafted_only", "note": "No recipient specified"}

        self._set_status(AgentStatus.COMPLETED)
        return self._make_result(task, output={"body": body, "send_result": send_result, "subject": subject, "to": to})


# ── Calendar Agent ────────────────────────────────────────────
class CalendarAgent(BaseAgent):
    agent_type = AgentType.CALENDAR
    system_prompt = """You are the Calendar Agent. You schedule meetings and create calendar events.
Extract event details from natural language.
Schedule events with appropriate time slots.
Include all relevant attendees and locations."""
    capabilities = ["event_scheduling", "calendar_management", "meeting_coordination"]
    default_tools = ["calendar_create_event"]

    async def execute(self, task: Task, context: AgentContext | None = None) -> TaskResult:
        self._set_status(AgentStatus.RUNNING)
        
        # Extract event details from description
        messages = self.build_messages(
            f"""Extract calendar event details from: {task.description}

Respond with JSON:
{{
  "title": "Event title",
  "start": "ISO datetime e.g. 2025-01-20T10:00:00",
  "end": "ISO datetime",
  "description": "Event description",
  "attendees": ["email@example.com"],
  "location": "Location or video link"
}}"""
        )
        details_json = await self.chat(messages, temperature=0.2)
        
        # Parse and create event
        s, e = details_json.find("{"), details_json.rfind("}") + 1
        event_details = {}
        if s >= 0 and e > s:
            try: event_details = json.loads(details_json[s:e])
            except: pass

        if event_details.get("title"):
            result = await self.use_tool("calendar_create_event", **event_details)
        else:
            result = {"status": "could not parse event details", "raw": details_json}

        self._set_status(AgentStatus.COMPLETED)
        return self._make_result(task, output={"event": result, "details": event_details})
