import { Injectable, signal } from '@angular/core';

@Injectable({ providedIn: 'root' })
export class TenantContextService {
  private readonly _tenantId = signal<string | null>(null);
  private readonly _tenantLabel = signal<string | null>(null);
  private readonly _tenantName = signal<string | null>(null);

  readonly tenantId = this._tenantId.asReadonly();
  readonly tenantLabel = this._tenantLabel.asReadonly();
  readonly tenantName = this._tenantName.asReadonly();

  setTenantId(tenantId: string): void {
    if (this._tenantId() !== tenantId) {
      this._tenantLabel.set(null);
      this._tenantName.set(null);
    }
    this._tenantId.set(tenantId);
  }

  setTenantDetails(details: { label: string; name: string }): void {
    this._tenantLabel.set(details.label);
    this._tenantName.set(details.name);
  }

  clear(): void {
    this._tenantId.set(null);
    this._tenantLabel.set(null);
    this._tenantName.set(null);
  }

  requireTenantId(): string {
    const tenantId = this._tenantId();
    if (!tenantId) {
      throw new Error('Tenant id is not set');
    }
    return tenantId;
  }
}
