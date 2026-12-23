import uuid
from datetime import datetime, timezone

from sqlalchemy import select, desc
from sqlalchemy.orm import Session

from app.database.models import Conversation, ConversationMessage


class ConversationError(Exception):
    pass


class ConversationService:

    def create_conversation(
        self,
        db: Session,
        user_id: int,
        title: str | None = None,
    ) -> Conversation:

        conversation = Conversation(
            user_id=user_id,
            title=title,
        )

        db.add(conversation)
        db.commit()
        db.refresh(conversation)

        return conversation

    def get_conversation(
        self,
        db: Session,
        conversation_id: uuid.UUID,
        user_id: int,
    ) -> Conversation:

        conversation = db.scalar(
            select(Conversation).where(
                Conversation.id == conversation_id,
                Conversation.user_id == user_id,
                Conversation.is_active.is_(True),
            )
        )

        if conversation is None:
            raise ConversationError(
                "Conversation not found."
            )

        return conversation

    def add_message(
        self,
        db: Session,
        conversation_id: uuid.UUID,
        role: str,
        content: str | None = None,
        tool_name: str | None = None,
        tool_call_id: str | None = None,
        tool_calls: dict | list | None = None,
        tool_result: dict | list | None = None,
        model: str | None = None,
        prompt_tokens: int = 0,
        completion_tokens: int = 0,
    ) -> ConversationMessage:

        if role not in {"user", "assistant", "tool"}:
            raise ConversationError("Invalid message role.")

        message = ConversationMessage(
            conversation_id=conversation_id,
            role=role,
            content=content,
            tool_name=tool_name,
            tool_call_id=tool_call_id,
            tool_calls=tool_calls,
            tool_result=tool_result,
            model=model,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
        )

        try:
            db.add(message)

            conversation = db.get(
                Conversation,
                conversation_id,
            )

            if conversation is None:
                raise ConversationError(
                    "Conversation not found."
                )

            conversation.updated_at = datetime.now(timezone.utc)

            db.commit()
            db.refresh(message)

            return message

        except Exception:
            db.rollback()
            raise



    def list_conversations(
        self,
        db: Session,
        user_id: int,
        limit: int = 100,
    ) -> list[Conversation]:

        if not 1 <= limit <= 200:
            raise ConversationError(
                "Conversation limit must be between 1 and 200."
            )

        conversations = db.scalars(
            select(Conversation)
            .where(
                Conversation.user_id == user_id,
                Conversation.is_active.is_(True),
            )
            .order_by(
                desc(Conversation.updated_at),
                desc(Conversation.created_at),
            )
            .limit(limit)
        ).all()

        return list(conversations)





    def get_history(
        self,
        db: Session,
        conversation_id: uuid.UUID,
        user_id: int,
        limit: int = 50,
    ) -> list[ConversationMessage]:

        if not 1 <= limit <= 200:
            raise ConversationError(
                "History limit must be between 1 and 200."
            )

        self.get_conversation(
            db,
            conversation_id,
            user_id,
        )

        messages = db.scalars(
            select(ConversationMessage)
            .where(
                ConversationMessage.conversation_id
                == conversation_id
            )
            .order_by(
                desc(ConversationMessage.created_at),
                desc(ConversationMessage.id),
            )
            .limit(limit)
        ).all()

        return list(reversed(messages))


conversation_service = ConversationService()