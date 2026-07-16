"""
AgentVerse — Planner, Research, Writer, Reviewer Agents
"""
from __future__ import annotations

import json
from typing import Any, Dict, List

from agents.base import BaseAgent
from models.agent import AgentType, AgentStatus
from models.memory import AgentContext
from models.task import Task, TaskResult, TaskStatus, ResearchResult, ReviewResult


# ── Planner Agent ─────────────────────────────────────────────
class PlannerAgent(BaseAgent):
    agent_type = AgentType.PLANNER
    system_prompt = """You are the Planner Agent. Given a task, create a detailed, actionable step-by-step execution plan.
    
Break down complex tasks into atomic, executable steps.
Identify dependencies between steps.
Estimate effort for each step (low/medium/high).
Output a structured JSON plan."""
    capabilities = ["task_planning", "dependency_analysis", "effort_estimation"]
    default_tools = []

    async def execute(self, task: Task, context: AgentContext | None = None) -> TaskResult:
        self._set_status(AgentStatus.RUNNING)
        messages = self.build_messages(
            f"Create a detailed execution plan for: {task.description}\nContext: {json.dumps(task.context)}"
        )
        content = await self.chat(messages, temperature=0.3)
        self._set_status(AgentStatus.COMPLETED)
        return self._make_result(task, output={"plan": content, "structured": self._try_parse_json(content)})

    def _try_parse_json(self, text: str) -> Dict | None:
        s, e = text.find("{"), text.rfind("}") + 1
        if s >= 0 and e > s:
            try: return json.loads(text[s:e])
            except: pass
        return None


# ── Research Agent ────────────────────────────────────────────
class ResearchAgent(BaseAgent):
    agent_type = AgentType.RESEARCH
    system_prompt = """You are the Research Agent. Your job is to gather comprehensive, accurate information on any topic.

Use search tools to find current information.
Visit relevant URLs for detailed content.
Synthesize findings into clear summaries with sources.
Always cite your sources with URLs."""
    capabilities = ["web_search", "url_extraction", "information_synthesis", "fact_checking"]
    default_tools = ["google_search", "duckduckgo_search", "web_browser"]

    async def execute(self, task: Task, context: AgentContext | None = None) -> TaskResult:
        self._set_status(AgentStatus.RUNNING)
        query = task.inputs.get("query", task.description)

        # Step 1: Search
        search_results = await self.use_tool("duckduckgo_search", query=query, num_results=5)
        sources = search_results if isinstance(search_results, list) else []

        # Step 2: Visit top results for full content
        detailed_content = []
        for source in sources[:2]:
            if url := (source.get("url") or source.get("href")):
                page = await self.use_tool("web_browser", url=url)
                if page and not isinstance(page, dict):
                    detailed_content.append(f"Source: {url}\n{page}")
                elif isinstance(page, dict) and page.get("content"):
                    detailed_content.append(f"Source: {url}\n{page['content']}")

        # Step 3: Synthesize
        research_context = f"Topic: {query}\n\nSearch Results:\n"
        for s in sources:
            research_context += f"- {s.get('title', '')}: {s.get('snippet', '')}\n  URL: {s.get('url', '')}\n"
        if detailed_content:
            research_context += f"\n\nDetailed Content:\n" + "\n\n---\n\n".join(detailed_content[:3])

        messages = self.build_messages(
            f"Synthesize a comprehensive research report on: {query}\n\n{research_context}"
        )
        summary = await self.chat(messages, temperature=0.3)

        self._set_status(AgentStatus.COMPLETED)
        result = ResearchResult(
            task_id=task.id, workflow_id=task.workflow_id, agent_type=self.agent_type.value,
            status=TaskStatus.COMPLETED, summary=summary, sources=sources,
            raw_content="\n\n".join(detailed_content),
            output={"summary": summary, "sources": sources},
        )
        return result


# ── Writer Agent ──────────────────────────────────────────────
class WriterAgent(BaseAgent):
    agent_type = AgentType.WRITER
    system_prompt = """You are the Writer Agent, an expert content creator and technical writer.

Produce high-quality, well-structured written content.
Adapt tone and style to the context (technical, creative, professional, casual).
Use markdown formatting for structure.
Be concise yet comprehensive."""
    capabilities = ["content_writing", "technical_writing", "creative_writing", "editing", "summarization"]
    default_tools = []

    async def execute(self, task: Task, context: AgentContext | None = None) -> TaskResult:
        self._set_status(AgentStatus.RUNNING)
        writing_context = ""
        if task.inputs.get("research_output"):
            writing_context = f"\n\nUse this research:\n{str(task.inputs['research_output'])[:3000]}"

        messages = self.build_messages(
            f"Write the following:\n{task.description}{writing_context}",
            history=context.conversation_history[-4:] if context else None,
        )
        content = await self.chat(messages, temperature=0.7, max_tokens=4096)
        self._set_status(AgentStatus.COMPLETED)
        return self._make_result(task, output={"content": content, "word_count": len(content.split())})


# ── Coding Agent ──────────────────────────────────────────────
class CoderAgent(BaseAgent):
    agent_type = AgentType.CODER
    system_prompt = """You are the Coding Agent, a senior software engineer.

Write clean, well-documented, production-quality code.
Follow best practices and design patterns.
Include error handling, type hints, and docstrings.
Provide clear explanations of your implementation.
Always include usage examples."""
    capabilities = ["code_generation", "debugging", "code_review", "architecture", "testing"]
    default_tools = ["python_exec", "file_write", "file_read"]

    async def execute(self, task: Task, context: AgentContext | None = None) -> TaskResult:
        self._set_status(AgentStatus.RUNNING)
        language = task.inputs.get("language", "python")
        
        messages = self.build_messages(f"""Language: {language}
Task: {task.description}
Write complete, runnable code with explanations.
Format: First the explanation, then the code in a markdown code block, then usage examples.""")
        content = await self.chat(messages, temperature=0.2, max_tokens=4096)

        # Extract code block
        code = self._extract_code(content)
        
        # Optionally execute if Python
        execution_result = None
        if language.lower() == "python" and code and task.inputs.get("execute", False):
            execution_result = await self.use_tool("python_exec", code=code)

        from models.task import CodeResult
        self._set_status(AgentStatus.COMPLETED)
        return CodeResult(
            task_id=task.id, workflow_id=task.workflow_id, agent_type=self.agent_type.value,
            status=TaskStatus.COMPLETED, language=language, code=code,
            explanation=content, output={"content": content, "code": code},
            execution_output=str(execution_result) if execution_result else None,
            execution_success=execution_result is not None,
        )

    def _extract_code(self, content: str) -> str:
        import re
        pattern = r"```(?:\w+)?\n(.*?)```"
        matches = re.findall(pattern, content, re.DOTALL)
        return matches[0].strip() if matches else ""


# ── Reviewer Agent ────────────────────────────────────────────
class ReviewerAgent(BaseAgent):
    agent_type = AgentType.REVIEWER
    system_prompt = """You are the Reviewer Agent, a quality assurance expert.

Evaluate content critically and constructively.
Check for accuracy, completeness, clarity, and quality.
Provide specific, actionable feedback.
Score content on a scale of 0-10.
Respond in structured JSON format."""
    capabilities = ["content_review", "code_review", "quality_assurance", "fact_checking"]
    default_tools = []

    async def execute(self, task: Task, context: AgentContext | None = None) -> TaskResult:
        self._set_status(AgentStatus.RUNNING)
        content_to_review = task.inputs.get("content", task.description)
        review_type = task.inputs.get("review_type", "general")

        prompt = f"""Review the following {review_type} content:

{content_to_review[:4000]}

Respond with JSON:
{{
  "approved": true/false,
  "score": 0-10,
  "feedback": "overall feedback",
  "strengths": ["list"],
  "suggestions": ["specific improvements"],
  "issues": ["critical issues if any"]
}}"""
        messages = self.build_messages(prompt)
        response = await self.chat(messages, temperature=0.2)

        # Parse review
        review_data = self._parse_review(response)
        self._set_status(AgentStatus.COMPLETED)
        return ReviewResult(
            task_id=task.id, workflow_id=task.workflow_id, agent_type=self.agent_type.value,
            status=TaskStatus.COMPLETED,
            approved=review_data.get("approved", True),
            score=float(review_data.get("score", 7.0)),
            feedback=review_data.get("feedback", response),
            suggestions=review_data.get("suggestions", []),
            issues=review_data.get("issues", []),
            output=review_data,
        )

    def _parse_review(self, response: str) -> Dict[str, Any]:
        s, e = response.find("{"), response.rfind("}") + 1
        if s >= 0 and e > s:
            try: return json.loads(response[s:e])
            except: pass
        return {"approved": True, "score": 7.0, "feedback": response, "suggestions": [], "issues": []}
