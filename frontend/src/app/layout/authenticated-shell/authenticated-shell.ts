import { Component, effect, inject } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { ActivatedRoute, RouterOutlet } from '@angular/router';
import { map, of } from 'rxjs';

import { PermissionCacheService } from '../../core/permissions/permission-cache.service';
import { TenantContextService } from '../../core/tenant/tenant-context.service';
import { TenantService } from '../../core/tenant/tenant.service';
import { SideNav } from '../side-nav/side-nav';

@Component({
  selector: 'app-authenticated-shell',
  imports: [RouterOutlet, SideNav],
  templateUrl: './authenticated-shell.html',
})
export class AuthenticatedShell {
  private readonly route = inject(ActivatedRoute);
  private readonly parentRoute = this.route.parent;
  private readonly tenantContext = inject(TenantContextService);
  private readonly tenantService = inject(TenantService);
  private readonly permissionCache = inject(PermissionCacheService);

  readonly tenantId = toSignal(
    this.parentRoute
      ? this.parentRoute.paramMap.pipe(map((params) => params.get('tenantId') ?? ''))
      : of(''),
    {
      initialValue: this.parentRoute?.snapshot.paramMap.get('tenantId') ?? '',
    },
  );

  constructor() {
    effect(() => {
      const id = this.tenantId();
      if (!id) {
        return;
      }
      this.tenantContext.setTenantId(id);
      this.permissionCache.prefetchSessionPermissions().subscribe();
      this.tenantService.getTenant(id).subscribe({
        next: (tenant) => {
          this.tenantContext.setTenantDetails({
            label: tenant.label,
            name: tenant.name,
          });
        },
      });
    });
  }
}
