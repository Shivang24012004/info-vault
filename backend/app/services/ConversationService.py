import uuid

from sqlalchemy.orm import Session

from app.models.Conversation import Conversation
from app.repositories.ConversationRepository import ConversationRepository
from app.repositories.TenantRepository import TenantRepository


class TenantNotFoundError(Exception):
    pass


class ConversationService:
    def __init__(self, db: Session):
        self.repository = ConversationRepository(db)
        self.tenants = TenantRepository(db)

    def create_conversation(
        self,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        title: str,
    ) -> Conversation:
        self._require_tenant(tenant_id)
        return self.repository.create(
            tenant_id=tenant_id,
            user_id=user_id,
            title=title.strip(),
        )

    def list_conversations(
        self,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        next_sequence_number: int = 0,
        limit: int = 100,
    ) -> list[Conversation]:
        self._require_tenant(tenant_id)
        return self.repository.list_conversations(
            tenant_id=tenant_id,
            user_id=user_id,
            next_sequence_number=next_sequence_number,
            limit=limit,
        )

    def delete_conversation(
        self,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        conversation_id: uuid.UUID,
    ) -> bool:
        self._require_tenant(tenant_id)
        return self.repository.delete(
            tenant_id=tenant_id,
            user_id=user_id,
            conversation_id=conversation_id,
        )

    def _require_tenant(self, tenant_id: uuid.UUID) -> None:
        if self.tenants.get_by_id(tenant_id) is None:
            raise TenantNotFoundError
