import { computed, inject, Injectable, signal } from '@angular/core';
import {
  catchError,
  finalize,
  map,
  Observable,
  of,
  shareReplay,
  switchMap,
  tap,
} from 'rxjs';

import { TenantContextService } from '../tenant/tenant-context.service';
import { PermissionService } from './permission.service';

/**
 * In-memory permission cache for the current browser session.
 * Never written to localStorage.
 */
@Injectable({ providedIn: 'root' })
export class PermissionCacheService {
  private readonly permissionService = inject(PermissionService);
  private readonly tenantContext = inject(TenantContextService);

  private readonly heldUris = signal<ReadonlySet<string>>(new Set());
  private readonly loaded = signal(false);
  private readonly loading = signal(false);

  private cacheTenantId: string | null = null;
  private knownRequested = new Set<string>();
  private inflight$: Observable<ReadonlySet<string>> | null = null;

  readonly isLoaded = this.loaded.asReadonly();
  readonly isLoading = this.loading.asReadonly();

  readonly canManageUserPermissions = computed(() => {
    const tenantId = this.tenantContext.tenantId();
    if (!tenantId) {
      return false;
    }
    return this.heldUris().has(this.permissionService.tenantAdminUri(tenantId));
  });

  readonly canUploadDocuments = computed(() => {
    const tenantId = this.tenantContext.tenantId();
    if (!tenantId) {
      return false;
    }
    const held = this.heldUris();
    return this.permissionService
      .documentWriteCandidateUris(tenantId)
      .some((uri) => held.has(uri));
  });

  readonly canManagePeople = computed(() => {
    const tenantId = this.tenantContext.tenantId();
    if (!tenantId) {
      return false;
    }
    const held = this.heldUris();
    return this.permissionService
      .peopleManageCandidateUris(tenantId)
      .some((uri) => held.has(uri));
  });

  /**
   * Ensures the given URIs have been checked via /permissions/check.
   * Only requests URIs that are not already known for this tenant.
   */
  ensure(permissionUris: string[]): Observable<ReadonlySet<string>> {
    const tenantId = this.tenantContext.requireTenantId();
    this.resetIfTenantChanged(tenantId);

    const unique = [...new Set(permissionUris.map((uri) => uri.trim()).filter(Boolean))];
    const missing = unique.filter((uri) => !this.knownRequested.has(uri));

    if (missing.length === 0) {
      return of(this.heldUris());
    }

    if (this.inflight$) {
      return this.inflight$.pipe(switchMap(() => this.ensure(unique)));
    }

    this.loading.set(true);

    this.inflight$ = this.permissionService.checkPermissionUris(missing).pipe(
      tap((response) => {
        for (const uri of missing) {
          this.knownRequested.add(uri);
        }
        const next = new Set(this.heldUris());
        for (const uri of response.permission_uris) {
          next.add(uri);
        }
        this.heldUris.set(next);
        this.loaded.set(true);
      }),
      map(() => this.heldUris()),
      catchError(() => {
        for (const uri of missing) {
          this.knownRequested.add(uri);
        }
        this.loaded.set(true);
        return of(this.heldUris());
      }),
      finalize(() => {
        this.loading.set(false);
        this.inflight$ = null;
      }),
      shareReplay({ bufferSize: 1, refCount: false }),
    );

    return this.inflight$;
  }

  /** Prefetch common permissions used across authenticated screens. */
  prefetchSessionPermissions(): Observable<ReadonlySet<string>> {
    const tenantId = this.tenantContext.requireTenantId();
    return this.ensure([
      this.permissionService.tenantAdminUri(tenantId),
      this.permissionService.documentsWriteUri(tenantId),
      this.permissionService.documentsAllUri(tenantId),
      this.permissionService.peopleAllUri(tenantId),
      this.permissionService.peopleWriteUri(tenantId),
    ]);
  }

  has(permissionUri: string): boolean {
    return this.heldUris().has(permissionUri);
  }

  hasAny(permissionUris: string[]): boolean {
    const held = this.heldUris();
    return permissionUris.some((uri) => held.has(uri));
  }

  clear(): void {
    this.heldUris.set(new Set());
    this.knownRequested = new Set();
    this.cacheTenantId = null;
    this.loaded.set(false);
    this.loading.set(false);
    this.inflight$ = null;
  }

  private resetIfTenantChanged(tenantId: string): void {
    if (this.cacheTenantId === tenantId) {
      return;
    }
    this.clear();
    this.cacheTenantId = tenantId;
  }
}
