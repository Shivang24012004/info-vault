import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { Observable } from 'rxjs';

import { API_BASE_URL } from '../api/api.config';
import { TenantResponse } from './tenant.types';

@Injectable({ providedIn: 'root' })
export class TenantService {
  private readonly http = inject(HttpClient);

  getTenant(tenantId: string): Observable<TenantResponse> {
    return this.http.get<TenantResponse>(`${API_BASE_URL}/tenants/${tenantId}`);
  }
}
