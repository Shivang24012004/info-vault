import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.Chat import Chat


class ChatRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(
        self,
        tenant_id: uuid.UUID,
        conversation_id: uuid.UUID,
        message: str,
        source: str,
    ) -> Chat:
        statement = select(
            func.coalesce(func.max(Chat.sequence_number), 0)
        ).where(
            Chat.tenant_id == tenant_id,
            Chat.conversation_id == conversation_id,
            Chat.deleted_at.is_(None),
        )
        sequence_number = int(self.db.scalar(statement) or 0) + 1

        chat = Chat(
            tenant_id=tenant_id,
            conversation_id=conversation_id,
            sequence_number=sequence_number,
            source=source,
            message=message,
        )
        self.db.add(chat)
        self.db.commit()
        self.db.refresh(chat)
        return chat

    def list_chats(
        self,
        tenant_id: uuid.UUID,
        conversation_id: uuid.UUID,
        next_sequence_number: int = 0,
        limit: int = 100,
    ) -> list[Chat]:
        statement = (
            select(Chat)
            .where(
                Chat.tenant_id == tenant_id,
                Chat.conversation_id == conversation_id,
                Chat.sequence_number >= next_sequence_number,
                Chat.deleted_at.is_(None),
            )
            .order_by(Chat.sequence_number.asc())
            .limit(limit)
        )
        return list(self.db.scalars(statement).all())

    def get_latest(
        self,
        tenant_id: uuid.UUID,
        conversation_id: uuid.UUID,
    ) -> Chat | None:
        statement = (
            select(Chat)
            .where(
                Chat.tenant_id == tenant_id,
                Chat.conversation_id == conversation_id,
                Chat.deleted_at.is_(None),
            )
            .order_by(Chat.sequence_number.desc())
            .limit(1)
        )
        return self.db.scalar(statement)
