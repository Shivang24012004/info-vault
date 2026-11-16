import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { Observable } from 'rxjs';

import { API_BASE_URL } from '../../../core/api/api.config';
import { LoginPayload, TokenResponse } from '../types/sign-in.types';

@Injectable({ providedIn: 'root' })
export class SignInService {
  private readonly http = inject(HttpClient);

  login(tenantId: string, payload: LoginPayload): Observable<TokenResponse> {
    return this.http.post<TokenResponse>(
      `${API_BASE_URL}/tenants/${tenantId}/auth/login`,
      payload,
    );
  }
}
