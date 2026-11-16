import { HttpClient, HttpParams } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { Observable } from 'rxjs';

import { API_BASE_URL } from '../../../core/api/api.config';
import { TenantContextService } from '../../../core/tenant/tenant-context.service';
import {
  AssignablePermissionOption,
  DocumentPermissionAction,
  ListPermissionsParams,
  PermissionAssignmentPayload,
  PermissionCatalogItem,
  PermissionUrisCheckResponse,
  UserPermissionResponse,
} from '../types/user-permissions.types';

/**
 * Workspace-level URIs the backend evaluators / UI recognize.
 * Many are never seeded into the permissions catalog (especially document ones).
 */
const WORKSPACE_PERMISSION_TEMPLATES: ReadonlyArray<{
  build: (tenantId: string) => string;
  label: string;
}> = [
  {
    build: (t) => `/${t}/*/*/*`,
    label: 'Tenant admin',
  },
  {
    build: (t) => `/${t}/permissions/*/*`,
    label: 'Manage permissions',
  },
  {
    build: (t) => `/${t}/user/*/*`,
    label: 'Manage people',
  },
  {
    build: (t) => `/${t}/user/*/write`,
    label: 'Create / update people',
  },
  {
    build: (t) => `/${t}/user/*/read`,
    label: 'View people',
  },
  {
    build: (t) => `/${t}/documents/*/*`,
    label: 'All documents',
  },
  {
    build: (t) => `/${t}/documents/*/write`,
    label: 'Write all documents',
  },
  {
    build: (t) => `/${t}/documents/*/read`,
    label: 'Read all documents',
  },
];

const DOCUMENT_ACTIONS: ReadonlyArray<{
  action: DocumentPermissionAction;
  label: string;
}> = [
  { action: 'read', label: 'Read' },
  { action: 'write', label: 'Write' },
  { action: '*', label: 'Full' },
];

@Injectable({ providedIn: 'root' })
export class UserPermissionsService {
  private readonly http = inject(HttpClient);
  private readonly tenantContext = inject(TenantContextService);

  listPermissions(params: ListPermissionsParams = {}): Observable<PermissionCatalogItem[]> {
    const tenantId = this.tenantContext.requireTenantId();
    let httpParams = new HttpParams();

    if (params.skip !== undefined) {
      httpParams = httpParams.set('skip', String(params.skip));
    }
    if (params.limit !== undefined) {
      httpParams = httpParams.set('limit', String(params.limit));
    }

    return this.http.get<PermissionCatalogItem[]>(
      `${API_BASE_URL}/tenants/${tenantId}/permissions`,
      { params: httpParams },
    );
  }

  assignPermissions(
    payload: PermissionAssignmentPayload,
  ): Observable<UserPermissionResponse[]> {
    const tenantId = this.tenantContext.requireTenantId();
    return this.http.patch<UserPermissionResponse[]>(
      `${API_BASE_URL}/tenants/${tenantId}/permissions/assignment`,
      payload,
    );
  }

  /**
   * Assign-modal-only check for a specific user: POST /permissions/check/{user_id}.
   * Independent of PermissionCacheService so session nav permissions stay untouched.
   */
  checkHeldPermissionUrisForUser(
    userId: string,
    permissionUris: string[],
  ): Observable<PermissionUrisCheckResponse> {
    const tenantId = this.tenantContext.requireTenantId();
    const unique = [...new Set(permissionUris.map((uri) => uri.trim()).filter(Boolean))];
    return this.http.post<PermissionUrisCheckResponse>(
      `${API_BASE_URL}/tenants/${tenantId}/permissions/check/${userId}`,
      { permission_uris: unique },
    );
  }

  /** Options from GET /permissions plus known URIs missing from that catalog. */
  buildWorkspaceOptions(
    catalog: PermissionCatalogItem[],
    tenantId: string = this.tenantContext.requireTenantId(),
  ): {
    catalogOptions: AssignablePermissionOption[];
    missingOptions: AssignablePermissionOption[];
  } {
    const catalogUris = new Set(catalog.map((item) => item.permission_uri));

    const catalogOptions: AssignablePermissionOption[] = catalog.map((item) => ({
      permission_uri: item.permission_uri,
      label: `${item.resource_type} / ${item.resource_id} / ${item.allowed_actions}`,
      description: item.permission_uri,
      missing_from_catalog: false,
    }));

    const missingOptions: AssignablePermissionOption[] = [];
    for (const template of WORKSPACE_PERMISSION_TEMPLATES) {
      const uri = template.build(tenantId);
      if (catalogUris.has(uri)) {
        continue;
      }
      missingOptions.push({
        permission_uri: uri,
        label: template.label,
        missing_from_catalog: true,
      });
    }

    return { catalogOptions, missingOptions };
  }

  documentPermissionUri(
    documentId: string,
    action: DocumentPermissionAction,
    tenantId: string = this.tenantContext.requireTenantId(),
  ): string {
    return `/${tenantId}/documents/${documentId}/${action}`;
  }

  documentActionOptions(): ReadonlyArray<{
    action: DocumentPermissionAction;
    label: string;
  }> {
    return DOCUMENT_ACTIONS;
  }
}
