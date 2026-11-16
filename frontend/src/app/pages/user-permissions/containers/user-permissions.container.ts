import { HttpErrorResponse } from '@angular/common/http';
import { Component, inject, OnInit, signal } from '@angular/core';

import { PermissionCacheService } from '../../../core/permissions/permission-cache.service';
import { PaginatedListView } from '../../../shared/components/paginated-list-view/paginated-list-view';
import { PeopleService } from '../../people/services/people.service';
import { PersonResponse } from '../../people/types/people.types';
import { AssignPermissionsModal } from '../components/assign-permissions-modal/assign-permissions-modal';
import { UserPermissionResponse } from '../types/user-permissions.types';

@Component({
  selector: 'app-user-permissions-page',
  imports: [PaginatedListView, AssignPermissionsModal],
  templateUrl: './user-permissions.container.html',
})
export class UserPermissionsContainer implements OnInit {
  private readonly peopleService = inject(PeopleService);
  private readonly permissionCache = inject(PermissionCacheService);

  readonly canManageUserPermissions = this.permissionCache.canManageUserPermissions;
  readonly people = signal<PersonResponse[]>([]);
  readonly page = signal(1);
  readonly pageSize = 20;
  readonly loading = signal(false);
  readonly error = signal<string | null>(null);
  readonly successMessage = signal<string | null>(null);
  readonly assignOpen = signal(false);
  readonly assignPersonId = signal<string | null>(null);

  ngOnInit(): void {
    this.loadPeople(this.page());
  }

  onPageChange(page: number): void {
    this.page.set(page);
    this.loadPeople(page);
  }

  onAssignClick(personId: string | null = null): void {
    this.successMessage.set(null);
    this.assignPersonId.set(personId);
    this.assignOpen.set(true);
  }

  onAssignClosed(): void {
    this.assignOpen.set(false);
    this.assignPersonId.set(null);
  }

  onAssigned(created: UserPermissionResponse[]): void {
    this.assignOpen.set(false);
    this.assignPersonId.set(null);
    const count = created.length;
    this.successMessage.set(
      count === 1
        ? 'Assigned 1 permission.'
        : `Assigned ${count} permissions.`,
    );
  }

  private loadPeople(page: number): void {
    this.loading.set(true);
    this.error.set(null);

    this.peopleService
      .listPeople({
        skip: (page - 1) * this.pageSize,
        limit: this.pageSize,
      })
      .subscribe({
        next: (people) => {
          this.people.set(people);
          this.loading.set(false);
        },
        error: (error: unknown) => {
          this.people.set([]);
          this.loading.set(false);
          this.error.set(this.toErrorMessage(error));
        },
      });
  }

  private toErrorMessage(error: unknown): string {
    if (error instanceof HttpErrorResponse) {
      if (error.status === 0) {
        return 'Could not reach the server. Check that the API is running.';
      }
      if (typeof error.error?.detail === 'string') {
        return error.error.detail;
      }
    }
    return 'People could not be loaded. Please try again.';
  }
}
