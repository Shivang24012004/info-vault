import { inject } from '@angular/core';
import { ActivatedRouteSnapshot, CanActivateFn, Router } from '@angular/router';

import { AuthService } from './auth.service';

export const authGuard: CanActivateFn = (route) => {
  const auth = inject(AuthService);
  const router = inject(Router);

  if (auth.isAuthenticated()) {
    return true;
  }

  const tenantId = findTenantId(route) ?? auth.tenantId();
  if (tenantId) {
    return router.createUrlTree(['/t', tenantId, 'sign-in']);
  }

  return router.createUrlTree(['/create-workspace']);
};

function findTenantId(route: ActivatedRouteSnapshot): string | null {
  let current: ActivatedRouteSnapshot | null = route;
  while (current) {
    const tenantId = current.paramMap.get('tenantId');
    if (tenantId) {
      return tenantId;
    }
    current = current.parent;
  }
  return null;
}
