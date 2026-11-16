import { DatePipe } from '@angular/common';
import { HttpErrorResponse } from '@angular/common/http';
import { Component, inject, OnInit, signal } from '@angular/core';

import { PermissionCacheService } from '../../../core/permissions/permission-cache.service';
import { TenantContextService } from '../../../core/tenant/tenant-context.service';
import { PaginatedListView } from '../../../shared/components/paginated-list-view/paginated-list-view';
import { CreatePersonModal } from '../components/create-person-modal/create-person-modal';
import { PeopleService } from '../services/people.service';
import { PersonResponse } from '../types/people.types';

@Component({
  selector: 'app-people-page',
  imports: [PaginatedListView, DatePipe, CreatePersonModal],
  templateUrl: './people.container.html',
})
export class PeopleContainer implements OnInit {
  private readonly peopleService = inject(PeopleService);
  private readonly tenantContext = inject(TenantContextService);
  private readonly permissionCache = inject(PermissionCacheService);

  readonly tenantId = this.tenantContext.tenantId;
  readonly canManagePeople = this.permissionCache.canManagePeople;
  readonly people = signal<PersonResponse[]>([]);
  readonly page = signal(1);
  readonly pageSize = 20;
  readonly loading = signal(false);
  readonly error = signal<string | null>(null);
  readonly createOpen = signal(false);

  ngOnInit(): void {
    this.loadPeople(this.page());
  }

  onPageChange(page: number): void {
    this.page.set(page);
    this.loadPeople(page);
  }

  onCreateClick(): void {
    this.createOpen.set(true);
  }

  onCreateClosed(): void {
    this.createOpen.set(false);
  }

  onCreated(person: PersonResponse): void {
    this.createOpen.set(false);
    this.page.set(1);
    this.people.update((current) =>
      [person, ...current.filter((item) => item.id !== person.id)].slice(
        0,
        this.pageSize,
      ),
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
