
import logging
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from app.ai.agent import SalesAssistantAgent, AgentError
from app.ai.conversation_service import (
    conversation_service,
    ConversationError,
)
from app.api.auth import get_current_user
from app.database.connection import get_db
from app.database.models import User
from app.tools.factory import build_tool_registry
from app.instructions.service import InstructionService


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/assistant",
    tags=["AI Assistant"],
)


class CreateConversationRequest(BaseModel):
    title: str | None = Field(default=None, max_length=200)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=10000)
    conversation_id: uuid.UUID | None = None

    @field_validator("message")
    @classmethod
    def validate_message(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Message cannot be empty.")
        return value


def serialize_conversation(conversation):
    return {
        "id": str(conversation.id),
        "title": conversation.title,
        "created_at": conversation.created_at.isoformat(),
        "updated_at": conversation.updated_at.isoformat(),
    }


def serialize_message(message):
    return {
        "id": message.id,
        "role": message.role,
        "content": message.content,
        "tool_name": message.tool_name,
        "tool_call_id": message.tool_call_id,
        "tool_calls": message.tool_calls,
        "tool_result": message.tool_result,
        "model": message.model,
        "created_at": message.created_at.isoformat(),
    }


@router.post("/conversations", status_code=status.HTTP_201_CREATED)
def create_conversation(
    request: CreateConversationRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    try:
        conversation = conversation_service.create_conversation(
            db=db,
            user_id=user.id,
            title=request.title,
        )
        return serialize_conversation(conversation)

    except Exception as exc:
        db.rollback()
        logger.exception("Failed to create conversation")
        raise HTTPException(
            status_code=500,
            detail="Could not create conversation.",
        ) from exc


@router.get("/conversations")
def list_conversations(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    try:
        conversations = conversation_service.list_conversations(
            db=db,
            user_id=user.id,
            limit=100,
        )

        return {
            "total": len(conversations),
            "items": [
                serialize_conversation(item)
                for item in conversations
            ],
        }

    except ConversationError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        logger.exception("Failed to list conversations")
        raise HTTPException(
            status_code=500,
            detail="Could not list conversations.",
        ) from exc
@router.get("/conversations/{conversation_id}")
def get_conversation_history(
    conversation_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    try:
        conversation = conversation_service.get_conversation(
            db=db,
            conversation_id=conversation_id,
            user_id=user.id,
        )

        history = conversation_service.get_history(
            db=db,
            conversation_id=conversation_id,
            user_id=user.id,
            limit=100,
        )

        return {
            "conversation": serialize_conversation(conversation),
            "messages": [
                serialize_message(message)
                for message in history
            ],
        }

    except ConversationError as exc:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found.",
        ) from exc

    except Exception as exc:
        db.rollback()
        logger.exception("Failed to retrieve conversation history")
        raise HTTPException(
            status_code=500,
            detail="Could not retrieve conversation history.",
        ) from exc


@router.post("/chat")
def chat(
    request: ChatRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    try:
        # 1. Get existing conversation or create a new one.
        if request.conversation_id:
            conversation = conversation_service.get_conversation(
                db=db,
                conversation_id=request.conversation_id,
                user_id=user.id,
            )
        else:
            conversation = conversation_service.create_conversation(
                db=db,
                user_id=user.id,
                title=request.message[:80],
            )

        # 2. Load previous conversation history.
        previous_messages = conversation_service.get_history(
            db=db,
            conversation_id=conversation.id,
            user_id=user.id,
            limit=40,
        )

        history = [
            {
                "role": item.role,
                "content": item.content,
            }
            for item in previous_messages
            if item.role in ("user", "assistant") and item.content
        ]

        # 3. Save current user message.
        conversation_service.add_message(
            db=db,
            conversation_id=conversation.id,
            role="user",
            content=request.message,
        )

        # 4. Build role-scoped tools.
        registry = build_tool_registry(db, user)

        # 5. Load active administrator instructions.
        active_instructions = InstructionService.list_instructions(
            db=db,
            active_only=True,
        )

        dynamic_instructions = [
            {
                "title": item.title,
                "instruction": item.instruction,
            }
            for item in active_instructions[:20]
        ]

        # 6. Run AI agent with dynamic instructions.
        agent = SalesAssistantAgent(
            registry=registry,
            dynamic_instructions=dynamic_instructions,
        )

        result = agent.run(
            user_message=request.message,
            history=history,
        )

        if not isinstance(result, dict) or not isinstance(
            result.get("answer"), str
        ):
            raise AgentError("Agent returned an invalid response.")

        # 7. Persist tool execution traces.
        for trace in result.get("tool_trace", []):
            conversation_service.add_message(
                db=db,
                conversation_id=conversation.id,
                role="assistant",
                content=None,
                tool_name=trace["tool_name"],
                tool_call_id=trace["tool_call_id"],
                tool_calls=[{
                    "id": trace["tool_call_id"],
                    "type": "function",
                    "function": {
                        "name": trace["tool_name"],
                        "arguments": trace["arguments"],
                    },
                }],
                tool_result=trace["result"],
                model=result.get("model"),
            )

        # 8. Save final assistant response.
        usage = result.get("usage") or {}

        assistant_message = conversation_service.add_message(
            db=db,
            conversation_id=conversation.id,
            role="assistant",
            content=result["answer"],
            model=result.get("model"),
            prompt_tokens=usage.get("prompt_tokens", 0),
            completion_tokens=usage.get("completion_tokens", 0),
        )

        # 9. Return response.
        return {
            "conversation_id": str(conversation.id),
            "answer": result["answer"],
            "executed_tools": result.get("executed_tools", []),
            "model": result.get("model"),
            "usage": usage,
            "message_id": assistant_message.id,
        }

    except ConversationError as exc:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found.",
        ) from exc

    except AgentError as exc:
        logger.exception("AI agent execution failed")
        raise HTTPException(
            status_code=502,
            detail="The AI assistant could not complete the request.",
        ) from exc

    except Exception as exc:
        db.rollback()
        logger.exception("Unexpected error in assistant chat")
        raise HTTPException(
            status_code=500,
            detail="An internal assistant error occurred.",
        ) from exc
