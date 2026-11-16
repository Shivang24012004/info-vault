import uuid

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.core.auth import require_current_tenant
from app.core.database import get_db
from app.models.User import User
from app.services.ConversationService import ConversationService, TenantNotFoundError
from app.types.Conversation import ConversationCreate, ConversationResponse

router = APIRouter(
    prefix="/conversations",
    tags=["Conversations"],
    dependencies=[Depends(require_current_tenant)],
)


@router.post(
    "",
    response_model=ConversationResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_conversation(
    tenant_id: uuid.UUID,
    payload: ConversationCreate,
    current_user: User = Depends(require_current_tenant),
    db: Session = Depends(get_db),
):
    try:
        return ConversationService(db).create_conversation(
            tenant_id=tenant_id,
            user_id=current_user.id,
            title=payload.title,
        )
    except TenantNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tenant not found",
        )


@router.get("", response_model=list[ConversationResponse])
def list_conversations(
    tenant_id: uuid.UUID,
    next_sequence_number: int = 0,
    limit: int = 100,
    current_user: User = Depends(require_current_tenant),
    db: Session = Depends(get_db),
):
    try:
        return ConversationService(db).list_conversations(
            tenant_id=tenant_id,
            user_id=current_user.id,
            next_sequence_number=next_sequence_number,
            limit=limit,
        )
    except TenantNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tenant not found",
        )


@router.delete(
    "/{conversation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_conversation(
    tenant_id: uuid.UUID,
    conversation_id: uuid.UUID,
    current_user: User = Depends(require_current_tenant),
    db: Session = Depends(get_db),
):
    try:
        deleted = ConversationService(db).delete_conversation(
            tenant_id=tenant_id,
            user_id=current_user.id,
            conversation_id=conversation_id,
        )
    except TenantNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tenant not found",
        )

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )

    return Response(status_code=status.HTTP_204_NO_CONTENT)
