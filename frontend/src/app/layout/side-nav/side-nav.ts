import { Component, computed, inject, input, signal } from '@angular/core';
import { RouterLink, RouterLinkActive } from '@angular/router';

import { PermissionCacheService } from '../../core/permissions/permission-cache.service';
import { TenantContextService } from '../../core/tenant/tenant-context.service';

const COLLAPSED_KEY = 'infovault.sidebar_collapsed';

type NavIcon = 'conversations' | 'documents' | 'people' | 'permissions';

interface NavItem {
  label: string;
  path: string;
  icon: NavIcon;
  requiresTenantAdmin?: boolean;
}

@Component({
  selector: 'app-side-nav',
  imports: [RouterLink, RouterLinkActive],
  templateUrl: './side-nav.html',
})
export class SideNav {
  readonly tenantId = input.required<string>();

  private readonly permissionCache = inject(PermissionCacheService);
  private readonly tenantContext = inject(TenantContextService);

  readonly collapsed = signal(localStorage.getItem(COLLAPSED_KEY) === 'true');
  readonly tenantLabel = this.tenantContext.tenantLabel;

  private readonly allItems: NavItem[] = [
    { label: 'Conversations', path: 'conversations', icon: 'conversations' },
    { label: 'Documents', path: 'documents', icon: 'documents' },
    { label: 'People', path: 'people', icon: 'people' },
    {
      label: 'User permission',
      path: 'user-permissions',
      icon: 'permissions',
      requiresTenantAdmin: true,
    },
  ];

  readonly items = computed(() =>
    this.allItems.filter(
      (item) =>
        !item.requiresTenantAdmin || this.permissionCache.canManageUserPermissions(),
    ),
  );

  toggle(): void {
    const next = !this.collapsed();
    this.collapsed.set(next);
    localStorage.setItem(COLLAPSED_KEY, String(next));
  }
}
