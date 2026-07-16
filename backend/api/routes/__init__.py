"""AgentVerse — api routes package."""
from fastapi import APIRouter

from api.routes.auth import router as auth_router
from api.routes.chat import router as chat_router
from api.routes.agents import router as agents_router
from api.routes.workflows import router as workflows_router
from api.routes.memory import router as memory_router
from api.routes.files import router as files_router
from api.routes.admin import router as admin_router

api_router = APIRouter()

api_router.include_router(auth_router)
api_router.include_router(chat_router)
api_router.include_router(agents_router)
api_router.include_router(workflows_router)
api_router.include_router(memory_router)
api_router.include_router(files_router)
api_router.include_router(admin_router)
