import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { Observable } from 'rxjs';

import { API_BASE_URL } from '../../../core/api/api.config';
import {
  TenantCreatePayload,
  TenantProvisioningResponse,
} from '../types/create-workspace.types';

@Injectable({ providedIn: 'root' })
export class CreateWorkspaceService {
  private readonly http = inject(HttpClient);

  createTenant(payload: TenantCreatePayload): Observable<TenantProvisioningResponse> {
    return this.http.post<TenantProvisioningResponse>(`${API_BASE_URL}/tenants`, payload);
  }
}
