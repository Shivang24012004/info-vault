import { DatePipe } from '@angular/common';
import { HttpErrorResponse } from '@angular/common/http';
import { Component, inject, OnInit, signal } from '@angular/core';

import { PermissionCacheService } from '../../../core/permissions/permission-cache.service';
import { TenantContextService } from '../../../core/tenant/tenant-context.service';
import { PaginatedListView } from '../../../shared/components/paginated-list-view/paginated-list-view';
import { UploadDocumentModal } from '../components/upload-document-modal/upload-document-modal';
import { DocumentsService } from '../services/documents.service';
import { DocumentResponse } from '../types/document.types';

@Component({
  selector: 'app-documents-page',
  imports: [PaginatedListView, DatePipe, UploadDocumentModal],
  templateUrl: './documents.container.html',
})
export class DocumentsContainer implements OnInit {
  private readonly documentsService = inject(DocumentsService);
  private readonly tenantContext = inject(TenantContextService);
  private readonly permissionCache = inject(PermissionCacheService);

  readonly tenantId = this.tenantContext.tenantId;
  readonly canUploadDocuments = this.permissionCache.canUploadDocuments;
  readonly documents = signal<DocumentResponse[]>([]);
  readonly page = signal(1);
  readonly pageSize = 20;
  readonly loading = signal(false);
  readonly error = signal<string | null>(null);
  readonly uploadOpen = signal(false);

  readonly documentRoute = (document: DocumentResponse) => [
    '/t',
    this.tenantContext.requireTenantId(),
    'documents',
    document.id,
  ];

  ngOnInit(): void {
    this.loadDocuments(this.page());
  }

  onPageChange(page: number): void {
    this.page.set(page);
    this.loadDocuments(page);
  }

  onUploadClick(): void {
    this.uploadOpen.set(true);
  }

  onUploadClosed(): void {
    this.uploadOpen.set(false);
  }

  onUploaded(document: DocumentResponse): void {
    this.uploadOpen.set(false);
    this.page.set(1);
    this.documents.update((current) => [
      document,
      ...current.filter((item) => item.id !== document.id),
    ].slice(0, this.pageSize));
  }

  private loadDocuments(page: number): void {
    this.loading.set(true);
    this.error.set(null);

    this.documentsService
      .listDocuments({
        skip: (page - 1) * this.pageSize,
        limit: this.pageSize,
      })
      .subscribe({
        next: (documents) => {
          this.documents.set(documents);
          this.loading.set(false);
        },
        error: (error: unknown) => {
          this.documents.set([]);
          this.loading.set(false);
          this.error.set(this.toErrorMessage(error));
        },
      });
  }

  formatSize(size: number): string {
    if (size < 1024) {
      return `${size} B`;
    }
    if (size < 1024 * 1024) {
      return `${(size / 1024).toFixed(1)} KB`;
    }
    return `${(size / (1024 * 1024)).toFixed(1)} MB`;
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
    return 'Documents could not be loaded. Please try again.';
  }
}
