"""
AgentVerse — LangGraph Workflow Graph
The main orchestration engine powered by LangGraph.
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from langgraph.graph import StateGraph, END

from agents import create_agent
from models.agent import AgentType
from models.memory import AgentContext
from models.task import Task, TaskStatus
from workflows.state import WorkflowState
from core.logging import get_logger

log = get_logger(__name__)


# ─────────────────────────────────────────────────────────────
# Node Functions
# ─────────────────────────────────────────────────────────────

async def supervisor_node(state: WorkflowState) -> Dict[str, Any]:
    """Step 1: Supervisor decomposes the request into a plan."""
    log.info("supervisor_node", workflow_id=state.workflow_id)

    agent = create_agent(AgentType.SUPERVISOR, workflow_id=state.workflow_id)
    task = Task(
        workflow_id=state.workflow_id,
        assigned_agent="supervisor",
        title="Analyse and plan",
        description=state.user_request,
        context=state.context,
    )
    result = await agent.execute(task)

    plan = result.output if result.status == TaskStatus.COMPLETED else {}
    agent_sequence = [step["agent"] for step in plan.get("plan", [])] if plan.get("plan") else ["writer"]

    return {
        "plan": plan,
        "agent_sequence": agent_sequence,
        "status": "planning",
        "started_at": datetime.now(timezone.utc),
        "active_agent": "supervisor",
        "completed_agents": ["supervisor"],
    }


async def execute_agent_node(state: WorkflowState) -> Dict[str, Any]:
    """Execute the next agent in the sequence."""
    next_agent_type = state.get_next_agent()
    if not next_agent_type:
        return {"status": "synthesizing"}

    log.info("execute_agent_node", agent=next_agent_type, workflow_id=state.workflow_id)

    try:
        agent = create_agent(next_agent_type, workflow_id=state.workflow_id)

        # Build inputs from previous agent results
        inputs: Dict[str, Any] = {}
        if "research" in state.agent_results:
            inputs["research_output"] = state.agent_results["research"].get("output", {})
        if "writer" in state.agent_results:
            inputs["writer_output"] = state.agent_results["writer"].get("output", {})

        # Find the matching plan step for this agent
        plan_steps = state.plan.get("plan", []) if state.plan else []
        step_data = next((s for s in plan_steps if s.get("agent") == next_agent_type), {})
        description = step_data.get("description", state.user_request)
        inputs.update(step_data.get("inputs", {}))

        task = Task(
            workflow_id=state.workflow_id,
            assigned_agent=next_agent_type,
            title=step_data.get("title", f"Execute {next_agent_type}"),
            description=description,
            context=state.context,
            inputs=inputs,
        )

        ctx = AgentContext(
            session_id=state.session_id,
            workflow_id=state.workflow_id,
            agent_type=next_agent_type,
            user_request=state.user_request,
        )

        result = await agent.execute(task, ctx)

        new_results = dict(state.agent_results)
        new_results[next_agent_type] = result.dict() if hasattr(result, "dict") else {"output": result.output}

        new_artifacts = list(state.artifacts)
        if result.artifacts:
            new_artifacts.extend(result.artifacts)

        completed = list(state.completed_agents)
        if next_agent_type not in completed:
            completed.append(next_agent_type)

        return {
            "agent_results": new_results,
            "artifacts": new_artifacts,
            "completed_agents": completed,
            "current_step_index": state.current_step_index + 1,
            "active_agent": next_agent_type,
            "status": "running",
        }

    except Exception as e:
        log.error("Agent execution failed", agent=next_agent_type, error=str(e))
        failed = list(state.failed_agents) + [next_agent_type]
        return {
            "failed_agents": failed,
            "current_step_index": state.current_step_index + 1,
            "status": "running" if state.retry_count < state.max_retries else "failed",
            "retry_count": state.retry_count + 1,
            "error": str(e),
        }


async def synthesize_node(state: WorkflowState) -> Dict[str, Any]:
    """Final step: Supervisor synthesizes all results into one output."""
    log.info("synthesize_node", workflow_id=state.workflow_id)

    supervisor = create_agent(AgentType.SUPERVISOR, workflow_id=state.workflow_id)

    from models.task import TaskResult
    results_for_synthesis: Dict[str, TaskResult] = {}
    for k, v in state.agent_results.items():
        if isinstance(v, dict):
            r = TaskResult(
                task_id="",
                workflow_id=state.workflow_id,
                agent_type=k,
                status=TaskStatus.COMPLETED,
                output=v.get("output", v),
            )
            results_for_synthesis[k] = r

    final_output = await supervisor.synthesize_results(state.user_request, results_for_synthesis)

    return {
        "final_output": final_output,
        "status": "completed",
        "completed_at": datetime.now(timezone.utc),
        "active_agent": None,
    }


# ─────────────────────────────────────────────────────────────
# Routing Logic
# ─────────────────────────────────────────────────────────────

def should_continue(state: WorkflowState) -> str:
    """Decide the next node after execute_agent_node."""
    if state.status == "failed":
        return "synthesize"
    if state.current_step_index >= len(state.agent_sequence):
        return "synthesize"
    return "execute_agent"


# ─────────────────────────────────────────────────────────────
# Build the Graph
# ─────────────────────────────────────────────────────────────

def build_workflow_graph() -> StateGraph:
    """Build and compile the LangGraph state machine."""
    # We use a dict-based state (LangGraph native)
    graph = StateGraph(dict)

    graph.add_node("supervisor", supervisor_node)
    graph.add_node("execute_agent", execute_agent_node)
    graph.add_node("synthesize", synthesize_node)

    graph.set_entry_point("supervisor")
    graph.add_edge("supervisor", "execute_agent")
    graph.add_conditional_edges(
        "execute_agent",
        lambda s: should_continue(WorkflowState(**s)),
        {
            "execute_agent": "execute_agent",
            "synthesize": "synthesize",
        },
    )
    graph.add_edge("synthesize", END)

    return graph.compile()


# Singleton compiled graph
_compiled_graph = None


def get_compiled_graph():
    global _compiled_graph
    if _compiled_graph is None:
        _compiled_graph = build_workflow_graph()
    return _compiled_graph


async def run_workflow(
    user_request: str,
    workflow_id: str,
    session_id: str,
    context: Dict[str, Any] | None = None,
) -> WorkflowState:
    """
    Execute a complete workflow and return the final state.
    This is the main entry point for workflow execution.
    """
    graph = get_compiled_graph()

    initial_state = {
        "workflow_id": workflow_id,
        "session_id": session_id,
        "user_request": user_request,
        "context": context or {},
        "plan": None,
        "agent_sequence": [],
        "current_step_index": 0,
        "agent_results": {},
        "artifacts": [],
        "final_output": None,
        "status": "pending",
        "active_agent": None,
        "completed_agents": [],
        "failed_agents": [],
        "retry_count": 0,
        "max_retries": 3,
        "total_prompt_tokens": 0,
        "total_completion_tokens": 0,
        "started_at": None,
        "completed_at": None,
        "error": None,
        "messages": [],
    }

    final_state = await graph.ainvoke(initial_state)
    return WorkflowState(**final_state)
