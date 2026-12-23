"""
REST API routes for GIKI Nexus AI Academic Assistant (Milestone 3).
Exposes the multi-agent Orchestrator -> Academic/Research Agents -> Grounded Response pipeline
and persistent per-account conversation history for logged-in users.
"""

from datetime import datetime, timedelta, timezone
import re
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.app.core.auth import AuthUser, get_current_user, load_session
from backend.app.database.session import get_db
from backend.app.models.teammates import AssistantConversation, AssistantMessage
from backend.app.services.assistant_service import AcademicAssistantService

router = APIRouter(
    prefix="/assistant",
    tags=["AI Academic Assistant"],
    dependencies=[Depends(load_session)],
)


class ChatTurn(BaseModel):
    role: str = Field(..., pattern="^(user|assistant)$")
    content: str


class AssistantAskRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=1000, description="Student academic or research question")
    history: List[ChatTurn] = Field(default_factory=list, description="Optional recent conversation turns")
    conversation_id: Optional[str] = Field(default=None, description="Optional existing conversation ID for signed-in users")


class ConversationRenameRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=160)


def get_assistant_service(request: Request) -> AcademicAssistantService:
    service = getattr(request.app.state, "assistant_service", None)
    if not service:
        raise HTTPException(status_code=500, detail="AI Academic Assistant is not initialized.")
    return service


def _require_signed_in_user() -> AuthUser:
    user = get_current_user()
    if not user:
        raise HTTPException(status_code=401, detail="Log in to view or manage saved chat history.")
    return user


def _derive_title(question: str) -> str:
    cleaned = re.sub(r"\s+", " ", (question or "").strip())
    if len(cleaned) <= 64:
        return cleaned or "New Chat"
    return cleaned[:61].rstrip() + "..."


def _get_user_conversation(db: Session, conversation_id: str, email: str) -> AssistantConversation:
    conv = (
        db.query(AssistantConversation)
        .filter(
            AssistantConversation.id == conversation_id,
            AssistantConversation.user_email == email.strip().lower(),
        )
        .first()
    )
    if not conv:
        raise HTTPException(status_code=404, detail=f"Conversation '{conversation_id}' not found.")
    return conv


@router.get("/status", summary="Get AI Assistant readiness and LLM provider configuration")
def assistant_status(service: AcademicAssistantService = Depends(get_assistant_service)) -> Dict[str, Any]:
    return service.get_status()


@router.get("/conversations", summary="List saved AI Assistant conversations for the signed-in user")
def list_conversations(db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    user = _require_signed_in_user()
    convs = (
        db.query(AssistantConversation)
        .filter(AssistantConversation.user_email == user.email.lower())
        .order_by(AssistantConversation.updated_at.desc(), AssistantConversation.created_at.desc())
        .limit(100)
        .all()
    )
    items: List[Dict[str, Any]] = []
    for c in convs:
        last_msg = c.messages[-1].content if c.messages else ""
        preview = re.sub(r"\s+", " ", last_msg).strip()
        if len(preview) > 90:
            preview = preview[:87].rstrip() + "..."
        items.append(
            {
                "id": c.id,
                "title": c.title,
                "message_count": len(c.messages),
                "preview": preview,
                "created_at": c.created_at.isoformat(),
                "updated_at": c.updated_at.isoformat(),
            }
        )
    return items


@router.get("/conversations/{conversation_id}", summary="Get a saved AI Assistant conversation and its messages")
def get_conversation(conversation_id: str, db: Session = Depends(get_db)) -> Dict[str, Any]:
    user = _require_signed_in_user()
    conv = _get_user_conversation(db, conversation_id, user.email)
    return {
        "id": conv.id,
        "title": conv.title,
        "created_at": conv.created_at.isoformat(),
        "updated_at": conv.updated_at.isoformat(),
        "messages": [
            {
                "id": m.id,
                "role": m.role,
                "content": m.content,
                "meta": m.meta,
                "created_at": m.created_at.isoformat(),
            }
            for m in conv.messages
        ],
    }


@router.patch("/conversations/{conversation_id}", summary="Rename a saved AI Assistant conversation")
def rename_conversation(
    conversation_id: str,
    payload: ConversationRenameRequest,
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    user = _require_signed_in_user()
    conv = _get_user_conversation(db, conversation_id, user.email)
    conv.title = payload.title.strip()
    conv.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(conv)
    return {
        "id": conv.id,
        "title": conv.title,
        "updated_at": conv.updated_at.isoformat(),
    }


@router.delete("/conversations/{conversation_id}", summary="Delete a saved AI Assistant conversation")
def delete_conversation(conversation_id: str, db: Session = Depends(get_db)) -> Dict[str, Any]:
    user = _require_signed_in_user()
    conv = _get_user_conversation(db, conversation_id, user.email)
    db.delete(conv)
    db.commit()
    return {"deleted": True, "id": conversation_id}


@router.post("/ask", summary="Ask the AI Academic Assistant")
def ask_assistant(
    payload: AssistantAskRequest,
    service: AcademicAssistantService = Depends(get_assistant_service),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    user = get_current_user()
    has_db = isinstance(db, Session)
    conv: Optional[AssistantConversation] = None
    history_turns = [t.model_dump() for t in payload.history]

    if user and has_db and payload.conversation_id:
        conv = _get_user_conversation(db, payload.conversation_id, user.email)
        if not history_turns and conv.messages:
            history_turns = [
                {"role": m.role, "content": m.content}
                for m in conv.messages[-10:]
            ]

    try:
        resp = service.ask(
            question=payload.question,
            history=history_turns,
            db=db if has_db else None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    if user and has_db:
        now = datetime.now(timezone.utc)
        bot_time = now + timedelta(microseconds=1)
        if conv is None:
            conv = AssistantConversation(
                user_email=user.email.lower(),
                title=_derive_title(payload.question),
                created_at=now,
                updated_at=bot_time,
            )
            db.add(conv)
            db.flush()
        else:
            conv.updated_at = bot_time

        db.add(
            AssistantMessage(
                conversation_id=conv.id,
                role="user",
                content=payload.question.strip(),
                created_at=now,
            )
        )
        db.add(
            AssistantMessage(
                conversation_id=conv.id,
                role="assistant",
                content=resp.get("answer", ""),
                meta={
                    "citations": resp.get("citations", []),
                    "llm_info": resp.get("llm_info"),
                    "question_type": resp.get("question_type"),
                    "agents_used": resp.get("agents_used", []),
                },
                created_at=bot_time,
            )
        )
        db.commit()
        resp["conversation_id"] = conv.id
        resp["conversation_title"] = conv.title
    else:
        resp["conversation_id"] = None

    return resp
