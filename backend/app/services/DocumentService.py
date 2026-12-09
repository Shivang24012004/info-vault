import uuid

from fastapi import BackgroundTasks
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.cloudinary import (
    SignedUploadUrl,
    create_signed_upload_url as generate_signed_upload_url,
)
from app.models.Document import Document
from app.models.Jobs import Jobs
from app.models.UserPermission import UserPermission
from app.repositories.DocumentRepository import DocumentRepository
from app.repositories.JobsRepository import JobsRepository
from app.repositories.TenantRepository import TenantRepository
from app.repositories.UserPermissionRepository import UserPermissionRepository
from app.tasks.DocumentChangeTask import document_change_task
from app.types.Document import DocumentResponse


class TenantNotFoundError(Exception):
    pass


class DuplicateDocumentError(Exception):
    pass


class DocumentService:
    """CRUD and lifecycle operations for tenant documents."""

    def __init__(self, db: Session):
        self.db = db
        self.repository = DocumentRepository(db)
        self.jobs = JobsRepository(db)
        self.tenants = TenantRepository(db)
        self.user_permissions = UserPermissionRepository(db)

    def create_signed_url(self, resource_type: str = "auto") -> SignedUploadUrl:
        return generate_signed_upload_url(resource_type=resource_type)

    def create_document(
        self,
        tenant_id: uuid.UUID,
        name: str,
        source_type: str,
        source_uri: str,
        size: int,
        checksum: str,
        background_tasks: BackgroundTasks,
        owner_user_id: uuid.UUID | None = None,
    ) -> Document:
        self._require_tenant(tenant_id)

        document = Document(
            tenant_id=tenant_id,
            name=name.strip(),
            source_type=source_type.strip(),
            source_uri=source_uri.strip(),
            size=size,
            checksum=checksum.strip(),
        )

        try:
            document = self.repository.create(document)

            if owner_user_id is not None:
                self._ensure_owner_write_permission(
                    tenant_id=tenant_id,
                    document_id=document.id,
                    owner_user_id=owner_user_id,
                )

            # Only enqueue extraction when this checksum is new for the tenant.
            if not self.repository.checksum_exist(tenant_id, document.checksum):
                self._queue_document_change(
                    tenant_id=tenant_id,
                    document=document,
                    background_tasks=background_tasks,
                    additional_data={"checksum": document.checksum},
                )
        except IntegrityError as exc:
            self.db.rollback()
            raise DuplicateDocumentError from exc

        return document

    def get_document(
        self,
        tenant_id: uuid.UUID,
        document_id: uuid.UUID,
    ) -> Document | None:
        return self.repository.get_by_id(tenant_id, document_id)

    def list_documents(
        self,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        skip: int = 0,
        limit: int = 100,
    ) -> list[DocumentResponse]:
        self._require_tenant(tenant_id)
        documents = self.repository.list_accessible_for_user(
            tenant_id=tenant_id,
            user_id=user_id,
            skip=skip,
            limit=limit,
        )
        return [
            DocumentResponse.model_validate(document)
            for document in documents
        ]

    def update_document(
        self,
        tenant_id: uuid.UUID,
        document_id: uuid.UUID,
        background_tasks: BackgroundTasks,
        name: str | None = None,
        source_type: str | None = None,
        source_uri: str | None = None,
        size: int | None = None,
        checksum: str | None = None,
    ) -> Document | None:
        document = self.repository.get_by_id(tenant_id, document_id)
        if document is None:
            return None

        old_checksum = document.checksum
        self._apply_document_updates(
            document,
            name=name,
            source_type=source_type,
            source_uri=source_uri,
            size=size,
            checksum=checksum,
        )

        try:
            document = self.repository.update(document)
        except IntegrityError as exc:
            self.db.rollback()
            raise DuplicateDocumentError from exc

        if old_checksum != document.checksum:
            self._queue_document_change(
                tenant_id=tenant_id,
                document=document,
                background_tasks=background_tasks,
                additional_data={
                    "old_checksum": old_checksum,
                    "checksum": document.checksum,
                },
            )

        return document

    def delete_document(
        self,
        tenant_id: uuid.UUID,
        document_id: uuid.UUID,
    ) -> Document | None:
        document = self.repository.get_by_id(tenant_id, document_id)
        if document is None:
            return None
        return self.repository.soft_delete(document)

    def _require_tenant(self, tenant_id: uuid.UUID) -> None:
        if self.tenants.get_by_id(tenant_id) is None:
            raise TenantNotFoundError

    def _ensure_owner_write_permission(
        self,
        tenant_id: uuid.UUID,
        document_id: uuid.UUID,
        owner_user_id: uuid.UUID,
    ) -> None:
        write_uri = f"/{tenant_id}/documents/{document_id}/*"
        existing = self.user_permissions.get_by_user_and_uri(
            tenant_id,
            owner_user_id,
            write_uri,
        )
        if existing is not None:
            return

        self.user_permissions.create(
            UserPermission(
                user_id=owner_user_id,
                tenant_id=tenant_id,
                permission_uri=write_uri,
            )
        )

    def _queue_document_change(
        self,
        tenant_id: uuid.UUID,
        document: Document,
        background_tasks: BackgroundTasks,
        additional_data: dict,
    ) -> None:
        job = self.jobs.create(
            Jobs(
                tenant_id=tenant_id,
                job_type="document_change",
                resource_type="document",
                resource_id=document.id,
                status="QUEUED",
                additional_data=additional_data,
            )
        )
        background_tasks.add_task(
            document_change_task,
            tenant_id=tenant_id,
            job_id=job.id,
            document_id=document.id,
        )

    @staticmethod
    def _apply_document_updates(
        document: Document,
        *,
        name: str | None,
        source_type: str | None,
        source_uri: str | None,
        size: int | None,
        checksum: str | None,
    ) -> None:
        updates = {
            "name": name,
            "source_type": source_type,
            "source_uri": source_uri,
            "size": size,
            "checksum": checksum,
        }
        for field, value in updates.items():
            if value is None:
                continue
            setattr(
                document,
                field,
                value.strip() if isinstance(value, str) else value,
            )
