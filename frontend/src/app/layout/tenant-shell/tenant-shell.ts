import { Component, effect, inject } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { ActivatedRoute, RouterOutlet } from '@angular/router';
import { map } from 'rxjs';

import { TenantContextService } from '../../core/tenant/tenant-context.service';

@Component({
  selector: 'app-tenant-shell',
  imports: [RouterOutlet],
  template: `<router-outlet />`,
})
export class TenantShell {
  private readonly route = inject(ActivatedRoute);
  private readonly tenantContext = inject(TenantContextService);

  private readonly tenantId = toSignal(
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
