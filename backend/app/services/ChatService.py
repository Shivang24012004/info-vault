import uuid

from sqlalchemy.orm import Session

from app.models.Chat import Chat
from app.repositories.ChatRepository import ChatRepository
from app.repositories.ConversationRepository import ConversationRepository
from app.repositories.TenantRepository import TenantRepository


class TenantNotFoundError(Exception):
    pass


class ConversationNotFoundError(Exception):
    pass


class ChatService:
    def __init__(self, db: Session):
        self.repository = ChatRepository(db)
        self.conversations = ConversationRepository(db)
        self.tenants = TenantRepository(db)

    def create_chat(
        self,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        conversation_id: uuid.UUID,
        message: str,
        source: str = "user",
    ) -> Chat:
        self._require_tenant(tenant_id)
        self._require_conversation(tenant_id, user_id, conversation_id)
        if source not in {"user", "system"}:
            raise ValueError("source must be 'user' or 'system'")
        return self.repository.create(
            tenant_id=tenant_id,
            conversation_id=conversation_id,
            message=message.strip(),
            source=source,
        )

    def list_chats(
        self,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        conversation_id: uuid.UUID,
        next_sequence_number: int = 0,
        limit: int = 100,
    ) -> list[Chat]:
        self._require_tenant(tenant_id)
        self._require_conversation(tenant_id, user_id, conversation_id)
        return self.repository.list_chats(
            tenant_id=tenant_id,
            conversation_id=conversation_id,
            next_sequence_number=next_sequence_number,
            limit=limit,
        )

    def get_latest_chat(
        self,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        conversation_id: uuid.UUID,
    ) -> Chat | None:
        self._require_tenant(tenant_id)
        self._require_conversation(tenant_id, user_id, conversation_id)
        return self.repository.get_latest(
            tenant_id=tenant_id,
            conversation_id=conversation_id,
        )

    def _require_tenant(self, tenant_id: uuid.UUID) -> None:
        if self.tenants.get_by_id(tenant_id) is None:
            raise TenantNotFoundError

    def _require_conversation(
        self,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        conversation_id: uuid.UUID,
    ) -> None:
        conversation = self.conversations.get_by_id(
            tenant_id=tenant_id,
            user_id=user_id,
            conversation_id=conversation_id,
        )
        if conversation is None:
            raise ConversationNotFoundError
