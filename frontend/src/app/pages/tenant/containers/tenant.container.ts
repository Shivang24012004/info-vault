import { Component, effect, inject } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { ActivatedRoute } from '@angular/router';
import { map } from 'rxjs';

import { TenantContextService } from '../../../core/tenant/tenant-context.service';

@Component({
  selector: 'app-tenant-page',
  template: `
    <h1>Tenant</h1>
    <p>Tenant ID: {{ tenantId() }}</p>
  `,
})
export class TenantContainer {
  private readonly route = inject(ActivatedRoute);
  private readonly tenantContext = inject(TenantContextService);

  readonly tenantId = toSignal(
    this.route.paramMap.pipe(map((params) => params.get('tenantId'))),
    { initialValue: this.route.snapshot.paramMap.get('tenantId') },
  );

  constructor() {
    effect(() => {
      const id = this.tenantId();
      if (id) {
        this.tenantContext.setTenantId(id);
      }
    });
  }
}
