import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { Observable } from 'rxjs';

import { API_BASE_URL } from '../api/api.config';
import { TenantContextService } from '../tenant/tenant-context.service';

export interface PermissionUrisCheckResponse {
  permission_uris: string[];
  count: number;
}

@Injectable({ providedIn: 'root' })
export class PermissionService {
  private readonly http = inject(HttpClient);
  private readonly tenantContext = inject(TenantContextService);

  checkPermissionUris(permissionUris: string[]): Observable<PermissionUrisCheckResponse> {
    const tenantId = this.tenantContext.requireTenantId();
    return this.http.post<PermissionUrisCheckResponse>(
      `${API_BASE_URL}/tenants/${tenantId}/permissions/check`,
      { permission_uris: permissionUris },
    );
  }

  tenantAdminUri(tenantId: string = this.tenantContext.requireTenantId()): string {
    return `/${tenantId}/*/*/*`;
  }

  documentsWriteUri(tenantId: string = this.tenantContext.requireTenantId()): string {
    return `/${tenantId}/documents/*/write`;
  }

  documentsAllUri(tenantId: string = this.tenantContext.requireTenantId()): string {
    return `/${tenantId}/documents/*/*`;
  }

  /** URIs that grant document upload/write in the first UI. */
  documentWriteCandidateUris(
    tenantId: string = this.tenantContext.requireTenantId(),
  ): string[] {
    return [
      this.documentsWriteUri(tenantId),
      this.documentsAllUri(tenantId),
      this.tenantAdminUri(tenantId),
    ];
  }

  peopleAllUri(tenantId: string = this.tenantContext.requireTenantId()): string {
    return `/${tenantId}/user/*/*`;
  }

  peopleWriteUri(tenantId: string = this.tenantContext.requireTenantId()): string {
    return `/${tenantId}/user/*/write`;
  }

  /** URIs that grant creating/managing people in the first UI. */
  peopleManageCandidateUris(
    tenantId: string = this.tenantContext.requireTenantId(),
  ): string[] {
    return [
      this.peopleAllUri(tenantId),
      this.peopleWriteUri(tenantId),
      this.tenantAdminUri(tenantId),
    ];
  }
}
