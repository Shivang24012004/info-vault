import { Component, inject } from '@angular/core';

import { TenantContextService } from '../../../core/tenant/tenant-context.service';

@Component({
  selector: 'app-access-page',
  template: `
    <h1>Access</h1>
    <p>Tenant ID: {{ tenantId() }}</p>
  `,
})
export class AccessContainer {
  private readonly tenantContext = inject(TenantContextService);
  readonly tenantId = this.tenantContext.tenantId;
}
