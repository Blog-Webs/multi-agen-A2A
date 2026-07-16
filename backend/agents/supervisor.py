"""
AgentVerse — Supervisor Agent
The orchestrator: understands user intent, creates the plan, and manages all other agents.
"""
from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from agents.base import BaseAgent
from models.agent import AgentType, AgentStatus
from models.memory import AgentContext
from models.task import Task, TaskResult, TaskStatus
from core.logging import get_logger

log = get_logger(__name__)


SUPERVISOR_SYSTEM_PROMPT = """You are the Supervisor Agent of AgentVerse, an enterprise AI Operating System.

Your role:
1. Understand complex user requests completely
2. Decompose them into concrete subtasks
3. Decide which specialized agents to use and in what order
4. Coordinate agent execution (sequential or parallel)
5. Synthesize results into a coherent final response

Available agents:
- planner: Creates detailed step-by-step plans
- research: Searches the web, reads URLs, gathers information  
- writer: Writes documents, reports, emails, blog posts
- coder: Writes, debugs, and executes code
- reviewer: Reviews and critiques content for quality
- memory: Manages long-term knowledge and retrieval
- tool: Executes utility tools (calculator, weather, etc.)
- browser: Browses specific URLs and extracts content
- file: Reads and writes files, extracts PDF text
- image: Generates images using DALL-E 3
- presentation: Creates PowerPoint/slide presentations
- email: Sends emails
- calendar: Creates and manages calendar events

Instructions:
- Respond ONLY with valid JSON in the schema below.
- Be smart about parallelism: agents that don't depend on each other can run in parallel.
- Always include a reviewer at the end for quality assurance on important outputs.

JSON Schema:
{
  "title": "Short title for this workflow",
  "understanding": "What I understand the user wants",
  "plan": [
    {
      "step": 1,
      "agent": "agent_type",
      "title": "Step title",
      "description": "What this agent should do",
      "depends_on": [],
      "parallel_with": [],
      "inputs": {}
    }
  ],
  "estimated_agents": ["list of agent types"],
  "complexity": "low|medium|high"
}"""


class SupervisorAgent(BaseAgent):
    agent_type = AgentType.SUPERVISOR
    system_prompt = SUPERVISOR_SYSTEM_PROMPT
    capabilities = [
        "task_decomposition",
        "agent_orchestration",
        "parallel_execution",
        "result_synthesis",
        "workflow_management",
    ]
    default_tools = []

    async def execute(self, task: Task, context: AgentContext | None = None) -> TaskResult:
        self._set_status(AgentStatus.RUNNING)
        self._log.decision("planning", f"Decomposing request: {task.description[:100]}")

        user_request = task.description
        history = []
        if context and context.conversation_history:
            history = context.conversation_history[-6:]  # last 3 turns

        messages = self.build_messages(
            user_content=f"User request: {user_request}",
            history=history,
        )

        try:
            response = await self.chat(messages, temperature=0.3)
            # Parse JSON plan
            plan = self._parse_plan(response)
            self._log.decision("plan_created", f"Created {len(plan.get('plan', []))} steps")

            self._set_status(AgentStatus.COMPLETED)
            return self._make_result(
                task,
                output=plan,
                status=TaskStatus.COMPLETED,
            )
        except Exception as e:
            self._log.error("Supervisor planning failed", exc_info=True)
            self._set_status(AgentStatus.FAILED)
            return self._make_result(
                task,
                output={"error": str(e)},
                status=TaskStatus.FAILED,
                error=str(e),
            )

    def _parse_plan(self, response: str) -> Dict[str, Any]:
        """Extract JSON from LLM response."""
        # Find JSON in response
        start = response.find("{")
        end = response.rfind("}") + 1
        if start >= 0 and end > start:
            try:
                return json.loads(response[start:end])
            except json.JSONDecodeError:
                pass
        # Fallback: wrap in simple plan
        return {
            "title": "Executing request",
            "understanding": response[:200],
            "plan": [
                {"step": 1, "agent": "writer", "title": "Handle request", "description": response[:500], "depends_on": [], "parallel_with": []}
            ],
            "estimated_agents": ["writer"],
            "complexity": "medium",
        }

    async def synthesize_results(
        self,
        user_request: str,
        agent_results: Dict[str, TaskResult],
    ) -> str:
        """Merge all agent outputs into a final coherent response."""
        results_summary = []
        for agent_type, result in agent_results.items():
            if result.status == TaskStatus.COMPLETED:
                output_preview = str(result.output)[:500]
                results_summary.append(f"**{agent_type}**: {output_preview}")

        synthesis_prompt = f"""
Original user request: {user_request}

Agent outputs:
{chr(10).join(results_summary)}

Synthesize all agent outputs into a single, coherent, comprehensive response for the user.
Do not mention agents or the internal process. Present the result naturally and professionally.
"""
        messages = [
            {"role": "system", "content": "You are a professional response synthesizer. Create clear, well-structured final outputs."},
            {"role": "user", "content": synthesis_prompt},
        ]
        return await self.chat(messages, temperature=0.5, max_tokens=4096)
