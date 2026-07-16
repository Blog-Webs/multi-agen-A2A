"""
AgentVerse — Chat & Streaming Routes
Handles the main user interaction, triggering LangGraph workflows, and streaming back results.
"""
from __future__ import annotations

import asyncio
import json
import uuid
from typing import Annotated, Any, Dict

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from sse_starlette.sse import EventSourceResponse

from api.dependencies import get_current_user
from models.message import ChatRequest, ChatResponse, StreamingChunk
from models.user import UserORM
from workflows.graph import run_workflow
from core.logging import get_logger

log = get_logger(__name__)
router = APIRouter(prefix="/chat", tags=["chat"])

# Connection manager for active WebSockets
class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}

    async def connect(self, websocket: WebSocket, session_id: str):
        await websocket.accept()
        self.active_connections[session_id] = websocket

    def disconnect(self, session_id: str):
        if session_id in self.active_connections:
            del self.active_connections[session_id]

    async def send_personal_message(self, message: str, session_id: str):
        if session_id in self.active_connections:
            await self.active_connections[session_id].send_text(message)

manager = ConnectionManager()


@router.post("/", response_model=ChatResponse)
async def chat_sync(
    request: ChatRequest,
    current_user: Annotated[UserORM, Depends(get_current_user)]
) -> Any:
    """Synchronous chat endpoint. Blocks until workflow completes."""
    session_id = request.session_id or str(uuid.uuid4())
    workflow_id = str(uuid.uuid4())
    
    # In a real app, you would dispatch to Celery or RQ here for true background processing
    # For this implementation, we await the LangGraph run directly.
    log.info("Starting synchronous workflow", workflow_id=workflow_id, user=current_user.id)
    
    final_state = await run_workflow(
        user_request=request.message,
        workflow_id=workflow_id,
        session_id=session_id,
        context={"user_id": str(current_user.id), **request.context}
    )
    
    return ChatResponse(
        session_id=session_id,
        workflow_id=workflow_id,
        message=final_state.final_output or "No output generated",
        agent_outputs=[{"agent": k, "output": v} for k,v in final_state.agent_results.items()],
        artifacts=final_state.artifacts,
        execution_time_ms=0.0  # Calculate from state timestamps
    )


@router.websocket("/ws/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str):
    """WebSocket endpoint for real-time chat and workflow updates."""
    await manager.connect(websocket, session_id)
    try:
        while True:
            data = await websocket.receive_text()
            
            # Parse incoming request
            try:
                request_data = json.loads(data)
                user_message = request_data.get("message")
                if not user_message:
                    continue
            except json.JSONDecodeError:
                await websocket.send_text(json.dumps({"error": "Invalid JSON"}))
                continue
                
            workflow_id = str(uuid.uuid4())
            
            # Start background task to run the workflow and stream updates
            # In a production app with multiple workers, use Redis Pub/Sub to route messages
            asyncio.create_task(
                _run_workflow_with_streaming(
                    user_message, workflow_id, session_id, websocket
                )
            )
            
    except WebSocketDisconnect:
        manager.disconnect(session_id)


async def _run_workflow_with_streaming(
    message: str, workflow_id: str, session_id: str, websocket: WebSocket
):
    """Runs the workflow and pushes status updates to the WebSocket."""
    # Notify start
    await websocket.send_json(
        StreamingChunk(
            type="status", 
            content="Workflow started", 
            workflow_id=workflow_id
        ).model_dump(mode="json")
    )
    
    # Run graph
    try:
        final_state = await run_workflow(
            user_request=message,
            workflow_id=workflow_id,
            session_id=session_id,
        )
        
        # We simulate the streaming chunks here for the demo.
        # A real LangGraph implementation would use astream() and yield events.
        await websocket.send_json(
            StreamingChunk(
                type="done", 
                content=final_state.final_output or "Workflow complete", 
                workflow_id=workflow_id,
                metadata={"artifacts": final_state.artifacts}
            ).model_dump(mode="json")
        )
        
    except Exception as e:
        log.error("Workflow failed in websocket", exc_info=True)
        await websocket.send_json(
            StreamingChunk(
                type="error", 
                content=str(e), 
                workflow_id=workflow_id
            ).model_dump(mode="json")
        )
