import uuid

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.models.Chat import Chat
from app.models.Conversation import Conversation


class ConversationRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(
        self,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        title: str,
    ) -> Conversation:
        statement = select(
            func.coalesce(func.max(Conversation.sequence_number), 0)
        ).where(
            Conversation.tenant_id == tenant_id,
            Conversation.user_id == user_id,
            Conversation.deleted_at.is_(None),
        )
        sequence_number = int(self.db.scalar(statement) or 0) + 1

        conversation = Conversation(
            tenant_id=tenant_id,
            user_id=user_id,
            title=title,
            sequence_number=sequence_number,
        )
        self.db.add(conversation)
        self.db.commit()
        self.db.refresh(conversation)
        return conversation

    def get_by_id(
        self,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        conversation_id: uuid.UUID,
    ) -> Conversation | None:
        statement = select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.tenant_id == tenant_id,
            Conversation.user_id == user_id,
            Conversation.deleted_at.is_(None),
        )
        return self.db.scalar(statement)

    def list_conversations(
        self,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        next_sequence_number: int = 0,
        limit: int = 100,
    ) -> list[Conversation]:
        """List conversations newest-first.

        next_sequence_number:
          0  -> first page
          >0 -> older page: sequence_number < next_sequence_number
        """
        filters = [
            Conversation.tenant_id == tenant_id,
            Conversation.user_id == user_id,
            Conversation.deleted_at.is_(None),
        ]
        if next_sequence_number > 0:
            filters.append(Conversation.sequence_number < next_sequence_number)

        statement = (
            select(Conversation)
            .where(*filters)
            .order_by(Conversation.sequence_number.desc())
            .limit(limit)
        )
        return list(self.db.scalars(statement).all())

    def delete(
        self,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        conversation_id: uuid.UUID,
    ) -> bool:
        statement = select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.tenant_id == tenant_id,
            Conversation.user_id == user_id,
        )
        conversation = self.db.scalar(statement)
        if conversation is None:
            return False

        self.db.execute(
            delete(Chat).where(
                Chat.conversation_id == conversation_id,
                Chat.tenant_id == tenant_id,
            )
        )
        self.db.delete(conversation)
        self.db.commit()
        return True
