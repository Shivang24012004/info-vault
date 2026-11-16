import { Component, inject } from '@angular/core';

import { TenantContextService } from '../../../core/tenant/tenant-context.service';

@Component({
  selector: 'app-settings-page',
  template: `
    <h1>Settings</h1>
    <p>Tenant ID: {{ tenantId() }}</p>
  `,
})
export class SettingsContainer {
  private readonly tenantContext = inject(TenantContextService);
  readonly tenantId = this.tenantContext.tenantId;
}
