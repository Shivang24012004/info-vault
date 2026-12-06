import logging
import uuid

from sqlalchemy.orm import Session

from app.core.opensearch import client as opensearch_client
from app.repositories.DocumentRepository import DocumentRepository
from app.repositories.UserPermissionRepository import UserPermissionRepository

logger = logging.getLogger(__name__)

INDEX = "document_chunks"
_DOCUMENT_ACTIONS = frozenset({"read", "write", "*"})


def document_access_uris(tenant_id: uuid.UUID, document_id: uuid.UUID) -> list[str]:
    return [
        f"/{tenant_id}/documents/{document_id}/read",
        f"/{tenant_id}/documents/{document_id}/write",
        f"/{tenant_id}/documents/{document_id}/*",
        f"/{tenant_id}/documents/*/*",
        f"/{tenant_id}/*/*/*",
    ]


def parse_document_acl_scope(
    permission_uri: str,
) -> tuple[uuid.UUID, uuid.UUID | None] | None:
    """Return (tenant_id, document_id|None) when URI grants document chunk access.

    document_id is None for tenant-wide / all-documents wildcards.
    """
    parts = permission_uri.strip().split("/")
    if len(parts) != 5 or parts[0] != "":
        return None

    _, tenant_part, resource_type, resource_id, action = parts
    try:
        tenant_id = uuid.UUID(tenant_part)
    except ValueError:
        return None

    if resource_type == "*" and resource_id == "*" and action == "*":
        return tenant_id, None

    if resource_type != "documents" or action not in _DOCUMENT_ACTIONS:
        return None

    if resource_id == "*":
        return tenant_id, None

    try:
        document_id = uuid.UUID(resource_id)
    except ValueError:
        return None

    return tenant_id, document_id


def sync_document_allowed_user_ids(
    db: Session,
    tenant_id: uuid.UUID,
    document_id: uuid.UUID,
) -> None:
    """Recompute allowed_user_ids on all OpenSearch chunks for one document."""
    user_ids = UserPermissionRepository(db).list_users_with_permission_uris(
        tenant_id=tenant_id,
        permission_uris=document_access_uris(tenant_id, document_id),
    )
    _set_allowed_user_ids(
        tenant_id=tenant_id,
        document_id=document_id,
        allowed_user_ids=user_ids,
    )


def sync_allowed_user_ids_for_permission_uri(
    db: Session,
    tenant_id: uuid.UUID,
    permission_uri: str,
) -> None:
    """Recompute OpenSearch ACLs affected by a document-related permission URI."""
    scope = parse_document_acl_scope(permission_uri)
    if scope is None:
        return

    uri_tenant_id, document_id = scope
    if uri_tenant_id != tenant_id:
        logger.warning(
            "Skipping OpenSearch ACL sync: URI tenant %s != request tenant %s",
            uri_tenant_id,
            tenant_id,
        )
        return

    if document_id is not None:
        sync_document_allowed_user_ids(db, tenant_id, document_id)
        return

    documents = DocumentRepository(db).list(tenant_id=tenant_id, skip=0, limit=10_000)
    for document in documents:
        sync_document_allowed_user_ids(db, tenant_id, document.id)


def grant_user_on_permission_uri(
    tenant_id: uuid.UUID,
    user_id: uuid.UUID,
    permission_uri: str,
) -> None:
    """Add user_id to allowed_user_ids for chunks covered by this URI (grant path)."""
    scope = parse_document_acl_scope(permission_uri)
    if scope is None:
        return

    uri_tenant_id, document_id = scope
    if uri_tenant_id != tenant_id:
        return

    _add_user_to_allowed(
        tenant_id=tenant_id,
        document_id=document_id,
        user_id=user_id,
    )


def sync_allowed_user_ids_for_assignments(
    db: Session,
    tenant_id: uuid.UUID,
    assignments: list[tuple[uuid.UUID, str]],
) -> None:
    """Sync OpenSearch ACLs after bulk permission grants.

    Uses additive updates for speed on grant; wildcards touch all tenant docs.
    """
    # Prefer additive grant for each assignment (idempotent).
    for user_id, permission_uri in assignments:
        try:
            grant_user_on_permission_uri(tenant_id, user_id, permission_uri)
        except Exception:
            logger.exception(
                "Failed OpenSearch ACL grant for user %s uri %s",
                user_id,
                permission_uri,
            )
            # Fall back to full recompute for this URI's scope.
            try:
                sync_allowed_user_ids_for_permission_uri(
                    db,
                    tenant_id,
                    permission_uri,
                )
            except Exception:
                logger.exception(
                    "Failed OpenSearch ACL recompute for uri %s",
                    permission_uri,
                )


def _add_user_to_allowed(
    tenant_id: uuid.UUID,
    document_id: uuid.UUID | None,
    user_id: uuid.UUID,
) -> None:
    must: list[dict] = [{"term": {"tenant_id": str(tenant_id)}}]
    if document_id is not None:
        must.append({"term": {"document_id": str(document_id)}})

    script = """
        if (ctx._source.allowed_user_ids == null) {
          ctx._source.allowed_user_ids = [params.user_id];
        } else if (!ctx._source.allowed_user_ids.contains(params.user_id)) {
          ctx._source.allowed_user_ids.add(params.user_id);
        }
    """
    try:
        opensearch_client.update_by_query(
            index=INDEX,
            body={
                "query": {"bool": {"must": must}},
                "script": {
                    "source": script,
                    "lang": "painless",
                    "params": {"user_id": str(user_id)},
                },
            },
            refresh=True,
            conflicts="proceed",
        )
    except Exception:
        logger.exception(
            "OpenSearch add allowed_user_ids failed tenant=%s document=%s user=%s",
            tenant_id,
            document_id,
            user_id,
        )
        raise


def _set_allowed_user_ids(
    tenant_id: uuid.UUID,
    document_id: uuid.UUID,
    allowed_user_ids: list[str],
) -> None:
    try:
        opensearch_client.update_by_query(
            index=INDEX,
            body={
                "query": {
                    "bool": {
                        "must": [
                            {"term": {"tenant_id": str(tenant_id)}},
                            {"term": {"document_id": str(document_id)}},
                        ]
                    }
                },
                "script": {
                    "source": "ctx._source.allowed_user_ids = params.allowed_user_ids;",
                    "lang": "painless",
                    "params": {"allowed_user_ids": allowed_user_ids},
                },
            },
            refresh=True,
            conflicts="proceed",
        )
    except Exception:
        logger.exception(
            "OpenSearch set allowed_user_ids failed tenant=%s document=%s",
            tenant_id,
            document_id,
        )
        raise
