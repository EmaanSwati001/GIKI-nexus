"""
REST API routes for GIKI Nexus AI Academic Assistant (Milestone 3).
Exposes the multi-agent Orchestrator -> Academic/Research Agents -> Grounded Response pipeline.
"""

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from backend.app.services.assistant_service import AcademicAssistantService

router = APIRouter(prefix="/assistant", tags=["AI Academic Assistant"])


class ChatTurn(BaseModel):
    role: str = Field(..., pattern="^(user|assistant)$")
    content: str


class AssistantAskRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=1000, description="Student academic or research question")
    history: List[ChatTurn] = Field(default_factory=list, description="Optional recent conversation turns")


def get_assistant_service(request: Request) -> AcademicAssistantService:
    service = getattr(request.app.state, "assistant_service", None)
    if not service:
        raise HTTPException(status_code=500, detail="AI Academic Assistant is not initialized.")
    return service


@router.get("/status", summary="Get AI Assistant readiness and LLM provider configuration")
def assistant_status(service: AcademicAssistantService = Depends(get_assistant_service)) -> Dict[str, Any]:
    return service.get_status()


@router.post("/ask", summary="Ask the AI Academic Assistant")
def ask_assistant(
    payload: AssistantAskRequest,
    service: AcademicAssistantService = Depends(get_assistant_service),
) -> Dict[str, Any]:
    try:
        return service.ask(
            question=payload.question,
            history=[t.model_dump() for t in payload.history],
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
