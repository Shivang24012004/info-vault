import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.auth import require_current_tenant
from app.core.cloudinary import SignedUploadUrl
from app.core.database import get_db
from app.helpers.PermissionEvaluator import (
    has_document_access,
    has_document_write_access,
)
from app.models.User import User
from app.services.ChatService import ChatService
from app.services.DocumentService import (
    DocumentService,
    DuplicateDocumentError,
    TenantNotFoundError,
)
from app.types.Document import DocumentCreate, DocumentResponse, DocumentUpdate, ChatQuery

router = APIRouter(
    prefix="/documents",
    tags=["Documents"],
    dependencies=[Depends(require_current_tenant)],
)


@router.post(
    "/signed-url",
    response_model=SignedUploadUrl,
)
def create_signed_url(
    tenant_id: uuid.UUID,
    current_user: User = Depends(require_current_tenant),
    resource_type: str = "auto",
    db: Session = Depends(get_db),
) -> SignedUploadUrl:
    has_document_write_access(
        tenant_id=tenant_id,
        user_id=current_user.id,
        throw_error=True,
        db=db,
    )
    return DocumentService(db).create_signed_url(resource_type=resource_type)

@router.post(
    "/query"
)
async def query(
    tenant_id: uuid.UUID,
    query: ChatQuery,
    current_user: User = Depends(require_current_tenant),
    db: Session = Depends(get_db),
):
    return StreamingResponse(
        ChatService(db).chat_response(
            tenant_id,
            query.query,
            query.conversation_id,
            current_user,
        ),
        media_type="application/x-ndjson",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )

@router.post(
    "",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_document(
    tenant_id: uuid.UUID,
    document_data: DocumentCreate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(require_current_tenant),
    db: Session = Depends(get_db),
) -> DocumentResponse:
    has_document_write_access(
        tenant_id=tenant_id,
        user_id=current_user.id,
        throw_error=True,
        db=db,
    )
    try:
        return DocumentService(db).create_document(
            tenant_id=tenant_id,
            name=document_data.name,
            source_type=document_data.source_type,
            source_uri=document_data.source_uri,
            size=document_data.size,
            checksum=document_data.checksum,
            background_tasks=background_tasks,
            owner_user_id=current_user.id,
        )
    except TenantNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tenant not found",
        )
    except DuplicateDocumentError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Document with this checksum already exists",
        )


@router.get(
    "",
    response_model=list[DocumentResponse],
)
def list_documents(
    tenant_id: uuid.UUID,
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(require_current_tenant),
    db: Session = Depends(get_db),
) -> list[DocumentResponse]:
    try:
        return DocumentService(db).list_documents(
            tenant_id=tenant_id,
            user_id=current_user.id,
            skip=skip,
            limit=limit,
        )
    except TenantNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tenant not found",
        )


@router.get(
    "/{document_id}",
    response_model=DocumentResponse,
)
def get_document(
    tenant_id: uuid.UUID,
    document_id: uuid.UUID,
    current_user: User = Depends(require_current_tenant),
    db: Session = Depends(get_db),
) -> DocumentResponse:
    has_document_access(
        tenant_id=tenant_id,
        user_id=current_user.id,
        document_id=document_id,
        throw_error=True,
        db=db,
    )
    document = DocumentService(db).get_document(tenant_id, document_id)
    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )
    return document


@router.patch(
    "/{document_id}",
    response_model=DocumentResponse,
)
def update_document(
    tenant_id: uuid.UUID,
    document_id: uuid.UUID,
    document_data: DocumentUpdate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(require_current_tenant),
    db: Session = Depends(get_db),
) -> DocumentResponse:
    has_document_write_access(
        tenant_id=tenant_id,
        user_id=current_user.id,
        document_id=document_id,
        throw_error=True,
        db=db,
    )
    try:
        document = DocumentService(db).update_document(
            tenant_id=tenant_id,
            document_id=document_id,
            background_tasks=background_tasks,
            name=document_data.name,
            source_type=document_data.source_type,
            source_uri=document_data.source_uri,
            size=document_data.size,
            checksum=document_data.checksum,
        )
    except DuplicateDocumentError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Document with this checksum already exists",
        )

    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )

    return document


@router.delete(
    "/{document_id}",
    response_model=DocumentResponse,
)
def delete_document(
    tenant_id: uuid.UUID,
    document_id: uuid.UUID,
    current_user: User = Depends(require_current_tenant),
    db: Session = Depends(get_db),
) -> DocumentResponse:
    has_document_write_access(
        tenant_id=tenant_id,
        user_id=current_user.id,
        document_id=document_id,
        throw_error=True,
        db=db,
    )
    document = DocumentService(db).delete_document(tenant_id, document_id)
    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )
    return document
