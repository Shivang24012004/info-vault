import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.auth import require_current_tenant
from app.core.database import get_db
from app.models.User import User
from app.services.ChatService import (
    ChatService,
    ConversationNotFoundError,
    TenantNotFoundError,
)
from app.types.Chat import ChatCreate, ChatResponse

router = APIRouter(
    prefix="/conversations/{conversation_id}/chats",
    tags=["Chats"],
    dependencies=[Depends(require_current_tenant)],
)


@router.post(
    "",
    response_model=ChatResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_chat(
    tenant_id: uuid.UUID,
    conversation_id: uuid.UUID,
    payload: ChatCreate,
    current_user: User = Depends(require_current_tenant),
    db: Session = Depends(get_db),
):
    try:
        return ChatService(db).create_chat(
            tenant_id=tenant_id,
            user_id=current_user.id,
            conversation_id=conversation_id,
            message=payload.message,
            source='user',
        )
    except TenantNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tenant not found",
        )
    except ConversationNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        )


@router.get("", response_model=list[ChatResponse])
def list_chats(
    tenant_id: uuid.UUID,
    conversation_id: uuid.UUID,
    next_sequence_number: int = 0,
    limit: int = 100,
    current_user: User = Depends(require_current_tenant),
    db: Session = Depends(get_db),
):
    try:
        return ChatService(db).list_chats(
            tenant_id=tenant_id,
            user_id=current_user.id,
            conversation_id=conversation_id,
            next_sequence_number=next_sequence_number,
            limit=limit,
        )
    except TenantNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tenant not found",
        )
    except ConversationNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )
