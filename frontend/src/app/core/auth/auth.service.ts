import { Injectable, computed, inject, signal } from '@angular/core';

import { PermissionCacheService } from '../permissions/permission-cache.service';
import { TenantContextService } from '../tenant/tenant-context.service';

const ACCESS_TOKEN_KEY = 'infovault.access_token';
const REFRESH_TOKEN_KEY = 'infovault.refresh_token';
const TENANT_ID_KEY = 'infovault.tenant_id';

@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly permissionCache = inject(PermissionCacheService);
  private readonly tenantContext = inject(TenantContextService);

  private readonly _accessToken = signal<string | null>(this.read(ACCESS_TOKEN_KEY));
  private readonly _refreshToken = signal<string | null>(this.read(REFRESH_TOKEN_KEY));
  private readonly _tenantId = signal<string | null>(this.read(TENANT_ID_KEY));

  readonly accessToken = this._accessToken.asReadonly();
  readonly refreshToken = this._refreshToken.asReadonly();
  readonly tenantId = this._tenantId.asReadonly();
  readonly isAuthenticated = computed(() => Boolean(this._accessToken()));

  setSession(tenantId: string, accessToken: string, refreshToken: string): void {
    localStorage.setItem(TENANT_ID_KEY, tenantId);
    localStorage.setItem(ACCESS_TOKEN_KEY, accessToken);
    localStorage.setItem(REFRESH_TOKEN_KEY, refreshToken);
    this._tenantId.set(tenantId);
    this._accessToken.set(accessToken);
    this._refreshToken.set(refreshToken);
  }

  clear(): void {
    localStorage.removeItem(TENANT_ID_KEY);
    localStorage.removeItem(ACCESS_TOKEN_KEY);
    localStorage.removeItem(REFRESH_TOKEN_KEY);
    this._tenantId.set(null);
    this._accessToken.set(null);
    this._refreshToken.set(null);
    this.permissionCache.clear();
    this.tenantContext.clear();
  }

  private read(key: string): string | null {
    return localStorage.getItem(key);
  }
}
