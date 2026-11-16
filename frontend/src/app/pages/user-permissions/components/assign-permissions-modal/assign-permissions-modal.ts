import { HttpErrorResponse } from '@angular/common/http';
import {
  Component,
  computed,
  ElementRef,
  HostListener,
  inject,
  input,
  OnInit,
  output,
  signal,
  viewChild,
} from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { forkJoin } from 'rxjs';

import { DocumentsService } from '../../../documents/services/documents.service';
import { DocumentResponse } from '../../../documents/types/document.types';
import { PeopleService } from '../../../people/services/people.service';
import { PersonResponse } from '../../../people/types/people.types';
import { UserPermissionsService } from '../../services/user-permissions.service';
import {
  AssignablePermissionOption,
  DocumentPermissionAction,
  UserPermissionResponse,
} from '../../types/user-permissions.types';

@Component({
  selector: 'app-assign-permissions-modal',
  imports: [ReactiveFormsModule],
  templateUrl: './assign-permissions-modal.html',
})
export class AssignPermissionsModal implements OnInit {
  private readonly fb = inject(FormBuilder);
  private readonly peopleService = inject(PeopleService);
  private readonly documentsService = inject(DocumentsService);
  private readonly userPermissionsService = inject(UserPermissionsService);
  private readonly personSearchInput = viewChild<ElementRef<HTMLInputElement>>('personSearchInput');

  /** When set, the person selector is locked to this user. */
  readonly preselectedPersonId = input<string | null>(null);

  readonly closed = output<void>();
  readonly assigned = output<UserPermissionResponse[]>();

  readonly people = signal<PersonResponse[]>([]);
  readonly catalogOptions = signal<AssignablePermissionOption[]>([]);
  readonly missingOptions = signal<AssignablePermissionOption[]>([]);
  readonly documents = signal<DocumentResponse[]>([]);
  readonly documentActions = this.userPermissionsService.documentActionOptions();

  /** Newly chosen URIs to assign (excludes already-held). */
  readonly selectedUris = signal<Set<string>>(new Set());
  /** URIs already held, discovered via modal-local /permissions/check. */
  readonly heldUris = signal<Set<string>>(new Set());
  private readonly checkedUris = new Set<string>();

  readonly personMenuOpen = signal(false);
  readonly personQuery = signal('');
  readonly selectedUserId = signal('');
  readonly selectedPerson = computed(() => {
    const userId = this.selectedUserId();
    if (!userId) {
      return null;
    }
    return this.people().find((person) => person.id === userId) ?? null;
  });
  readonly filteredPeople = computed(() => {
    const query = this.personQuery().trim().toLowerCase();
    const people = this.people();
    if (!query) {
      return people;
    }
    return people.filter((person) => {
      const haystack = `${person.first_name} ${person.last_name} ${person.email}`.toLowerCase();
      return haystack.includes(query);
    });
  });
  readonly personPickerLocked = computed(() => !!this.preselectedPersonId());

  readonly loading = signal(true);
  readonly loadingMoreDocuments = signal(false);
  readonly checkingHeld = signal(false);
  readonly documentsHasMore = signal(true);
  readonly submitting = signal(false);
  readonly errorMessage = signal<string | null>(null);

  private readonly documentPageSize = 20;
  private documentsSkip = 0;

  readonly form = this.fb.nonNullable.group({
    user_id: ['', [Validators.required]],
  });

  ngOnInit(): void {
    const lockedUserId = this.preselectedPersonId();
    if (lockedUserId) {
      this.setSelectedUserId(lockedUserId);
      this.form.controls.user_id.disable();
    }
    this.loadInitialData();
  }

  @HostListener('document:keydown.escape')
  onEscape(): void {
    if (this.personMenuOpen()) {
      this.closePersonMenu();
    }
  }

  onBackdropClick(event: MouseEvent): void {
    if (event.target === event.currentTarget && !this.submitting()) {
      this.closed.emit();
    }
  }

  onCancel(): void {
    if (this.submitting()) {
      return;
    }
    this.closed.emit();
  }

  togglePersonMenu(): void {
    if (this.submitting() || this.personPickerLocked() || this.people().length === 0) {
      return;
    }
    if (this.personMenuOpen()) {
      this.closePersonMenu();
      return;
    }
    this.personMenuOpen.set(true);
    this.personQuery.set('');
    queueMicrotask(() => this.personSearchInput()?.nativeElement.focus());
  }

  closePersonMenu(): void {
    this.personMenuOpen.set(false);
    this.personQuery.set('');
  }

  onPersonQueryInput(event: Event): void {
    const value = (event.target as HTMLInputElement).value;
    this.personQuery.set(value);
  }

  selectPerson(person: PersonResponse): void {
    if (this.submitting() || this.personPickerLocked()) {
      return;
    }
    this.setSelectedUserId(person.id);
    this.form.controls.user_id.markAsTouched();
    this.closePersonMenu();
    this.errorMessage.set(null);
    this.selectedUris.set(new Set());
    this.refreshHeldForVisibleUris();
  }

  private setSelectedUserId(userId: string): void {
    this.selectedUserId.set(userId);
    this.form.controls.user_id.setValue(userId);
  }

  personInitials(person: PersonResponse): string {
    const first = person.first_name.trim().charAt(0);
    const last = person.last_name.trim().charAt(0);
    return `${first}${last}`.toUpperCase() || person.email.charAt(0).toUpperCase();
  }

  personDisplayName(person: PersonResponse): string {
    return `${person.first_name} ${person.last_name}`.trim();
  }

  isHeld(uri: string): boolean {
    return this.heldUris().has(uri);
  }

  isChecked(uri: string): boolean {
    return this.isHeld(uri) || this.selectedUris().has(uri);
  }

  togglePermission(uri: string): void {
    if (this.submitting() || this.isHeld(uri)) {
      return;
    }
    const next = new Set(this.selectedUris());
    if (next.has(uri)) {
      next.delete(uri);
    } else {
      next.add(uri);
    }
    this.selectedUris.set(next);
    this.errorMessage.set(null);
  }

  documentUri(documentId: string, action: DocumentPermissionAction): string {
    return this.userPermissionsService.documentPermissionUri(documentId, action);
  }

  onDocumentsScroll(event: Event): void {
    const el = event.target as HTMLElement;
    const nearBottom = el.scrollTop + el.clientHeight >= el.scrollHeight - 48;
    if (nearBottom) {
      this.loadMoreDocuments();
    }
  }

  submit(): void {
    this.form.markAllAsTouched();
    const userId = this.form.getRawValue().user_id;
    const uris = [...this.selectedUris()].filter((uri) => !this.heldUris().has(uri));

    if (!userId || this.form.controls.user_id.invalid || this.submitting()) {
      return;
    }
    if (uris.length === 0) {
      this.errorMessage.set('Select at least one new permission to assign.');
      return;
    }

    this.submitting.set(true);
    this.errorMessage.set(null);

    this.userPermissionsService
      .assignPermissions({
        assignment: {
          [userId]: uris,
        },
      })
      .subscribe({
        next: (created) => {
          this.submitting.set(false);
          this.assigned.emit(created);
        },
        error: (error: unknown) => {
          this.submitting.set(false);
          this.errorMessage.set(this.toErrorMessage(error));
        },
      });
  }

  private loadInitialData(): void {
    this.loading.set(true);
    this.errorMessage.set(null);

    forkJoin({
      people: this.peopleService.listPeople({ skip: 0, limit: 100 }),
      permissions: this.userPermissionsService.listPermissions({ skip: 0, limit: 100 }),
      documents: this.documentsService.listDocuments({
        skip: 0,
        limit: this.documentPageSize,
      }),
    }).subscribe({
      next: ({ people, permissions, documents }) => {
        this.people.set(people);
        const { catalogOptions, missingOptions } =
          this.userPermissionsService.buildWorkspaceOptions(permissions);
        this.catalogOptions.set(catalogOptions);
        this.missingOptions.set(missingOptions);
        this.documents.set(documents);
        this.documentsSkip = documents.length;
        this.documentsHasMore.set(documents.length >= this.documentPageSize);
        this.loading.set(false);

        if (this.selectedUserId()) {
          this.refreshHeldForVisibleUris();
        }
      },
      error: (error: unknown) => {
        this.loading.set(false);
        this.errorMessage.set(
          this.toErrorMessage(error, 'People, permissions, or documents could not be loaded.'),
        );
      },
    });
  }

  private loadMoreDocuments(): void {
    if (this.loadingMoreDocuments() || !this.documentsHasMore() || this.loading()) {
      return;
    }

    this.loadingMoreDocuments.set(true);
    this.documentsService
      .listDocuments({
        skip: this.documentsSkip,
        limit: this.documentPageSize,
      })
      .subscribe({
        next: (page) => {
          this.documents.update((current) => {
            const seen = new Set(current.map((doc) => doc.id));
            return [...current, ...page.filter((doc) => !seen.has(doc.id))];
          });
          this.documentsSkip += page.length;
          this.documentsHasMore.set(page.length >= this.documentPageSize);
          this.loadingMoreDocuments.set(false);
          this.checkHeldUris(this.documentUrisFor(page));
        },
        error: (error: unknown) => {
          this.loadingMoreDocuments.set(false);
          this.errorMessage.set(
            this.toErrorMessage(error, 'More documents could not be loaded.'),
          );
        },
      });
  }

  private refreshHeldForVisibleUris(): void {
    const workspaceUris = [
      ...this.catalogOptions().map((option) => option.permission_uri),
      ...this.missingOptions().map((option) => option.permission_uri),
    ];
    const documentUris = this.documentUrisFor(this.documents());
    this.checkedUris.clear();
    this.heldUris.set(new Set());
    this.checkHeldUris([...workspaceUris, ...documentUris]);
  }

  private documentUrisFor(documents: DocumentResponse[]): string[] {
    const uris: string[] = [];
    for (const document of documents) {
      for (const action of this.documentActions) {
        uris.push(this.documentUri(document.id, action.action));
      }
    }
    return uris;
  }

  /** Modal-local POST /check/{user_id} — never touches PermissionCacheService. */
  private checkHeldUris(permissionUris: string[]): void {
    const userId = this.selectedUserId();
    if (!userId) {
      return;
    }

    const pending = [
      ...new Set(
        permissionUris
          .map((uri) => uri.trim())
          .filter((uri) => uri && !this.checkedUris.has(uri)),
      ),
    ];
    if (pending.length === 0) {
      return;
    }

    for (const uri of pending) {
      this.checkedUris.add(uri);
    }

    this.checkingHeld.set(true);
    this.userPermissionsService.checkHeldPermissionUrisForUser(userId, pending).subscribe({
      next: (response) => {
        // Ignore stale responses if the person changed mid-flight.
        if (this.selectedUserId() === userId && response.permission_uris.length > 0) {
          const next = new Set(this.heldUris());
          for (const uri of response.permission_uris) {
            next.add(uri);
          }
          this.heldUris.set(next);

          if (this.selectedUris().size > 0) {
            const selected = new Set(this.selectedUris());
            let changed = false;
            for (const uri of response.permission_uris) {
              if (selected.delete(uri)) {
                changed = true;
              }
            }
            if (changed) {
              this.selectedUris.set(selected);
            }
          }
        }
        if (this.selectedUserId() === userId) {
          this.checkingHeld.set(false);
        }
      },
      error: () => {
        if (this.selectedUserId() !== userId) {
          return;
        }
        for (const uri of pending) {
          this.checkedUris.delete(uri);
        }
        this.checkingHeld.set(false);
      },
    });
  }

  private toErrorMessage(error: unknown, fallback = 'Assignment failed. Please try again.'): string {
    if (error instanceof HttpErrorResponse) {
      if (error.status === 403) {
        return 'You do not have permission to assign user permissions.';
      }
      if (error.status === 0) {
        return 'Could not reach the server. Check that the API is running.';
      }
      if (typeof error.error?.detail === 'string') {
        return error.error.detail;
      }
    }
    return fallback;
  }
}
