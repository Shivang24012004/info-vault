import { HttpClient, HttpParams } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { Observable } from 'rxjs';

import { API_BASE_URL } from '../../../core/api/api.config';
import { TenantContextService } from '../../../core/tenant/tenant-context.service';
import {
  ListPeopleParams,
  PersonCreatePayload,
  PersonResponse,
} from '../types/people.types';

@Injectable({ providedIn: 'root' })
export class PeopleService {
  private readonly http = inject(HttpClient);
  private readonly tenantContext = inject(TenantContextService);

  listPeople(params: ListPeopleParams = {}): Observable<PersonResponse[]> {
    const tenantId = this.tenantContext.requireTenantId();
    let httpParams = new HttpParams();

    if (params.skip !== undefined) {
      httpParams = httpParams.set('skip', String(params.skip));
    }
    if (params.limit !== undefined) {
      httpParams = httpParams.set('limit', String(params.limit));
    }

    return this.http.get<PersonResponse[]>(
      `${API_BASE_URL}/tenants/${tenantId}/users`,
      { params: httpParams },
    );
  }

  createPerson(payload: PersonCreatePayload): Observable<PersonResponse> {
    const tenantId = this.tenantContext.requireTenantId();
    return this.http.post<PersonResponse>(
      `${API_BASE_URL}/tenants/${tenantId}/users`,
      payload,
    );
  }
}
