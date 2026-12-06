import { DatePipe } from '@angular/common';
import { HttpErrorResponse } from '@angular/common/http';
import { Component, computed, effect, inject, signal } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { NgxDocViewerComponent, ViewerType } from 'ngx-doc-viewer';
import { map } from 'rxjs';

import { TenantContextService } from '../../../core/tenant/tenant-context.service';
import { DocumentsService } from '../../documents/services/documents.service';
import { DocumentResponse } from '../../documents/types/document.types';

@Component({
  selector: 'app-document-detail-page',
  imports: [NgxDocViewerComponent, RouterLink, DatePipe],
  templateUrl: './document-detail.container.html',
  styles: `
    :host {
      display: block;
    }

    .document-viewer {
      display: block;
      width: 100%;
      height: 100%;
    }
  `,
})
export class DocumentDetailContainer {
  private readonly documentsService = inject(DocumentsService);
  private readonly route = inject(ActivatedRoute);
  private readonly tenantContext = inject(TenantContextService);

  readonly tenantId = this.tenantContext.tenantId;
  readonly documentId = toSignal(
    this.route.paramMap.pipe(map((params) => params.get('documentId'))),
    { initialValue: this.route.snapshot.paramMap.get('documentId') },
  );

  readonly document = signal<DocumentResponse | null>(null);
  readonly loading = signal(true);
  readonly error = signal<string | null>(null);

  readonly isPreviewable = computed(() => {
    const uri = this.document()?.source_uri;
    return Boolean(uri && !uri.startsWith('pending://'));
  });

  readonly viewer = computed<ViewerType>(() => {
    const doc = this.document();
    if (!doc) {
      return 'google';
    }
    return this.resolveViewer(doc);
  });

  constructor() {
    effect(() => {
      const id = this.documentId();
      if (id) {
        this.loadDocument(id);
      }
    });
  }

  openSource(): void {
    const uri = this.document()?.source_uri;
    if (!uri || uri.startsWith('pending://')) {
      return;
    }
    window.open(uri, '_blank', 'noopener,noreferrer');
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

  private loadDocument(documentId: string): void {
    this.loading.set(true);
    this.error.set(null);
    this.document.set(null);

    this.documentsService.getDocument(documentId).subscribe({
      next: (document) => {
        this.document.set(document);
        this.loading.set(false);
      },
      error: (error: unknown) => {
        this.document.set(null);
        this.loading.set(false);
        this.error.set(this.toErrorMessage(error));
      },
    });
  }

  private resolveViewer(document: DocumentResponse): ViewerType {
    const type = document.source_type.toLowerCase();
    const uri = document.source_uri.toLowerCase();
    const name = document.name.toLowerCase();
    const haystack = `${type} ${uri} ${name}`;

    if (
      /\b(png|jpe?g|gif|webp|bmp|svg|image\/)\b/.test(haystack) ||
      type.startsWith('image/')
    ) {
      return 'url';
    }

    if (
      /\b(docx?|xlsx?|pptx?|msword|spreadsheetml|presentationml|officedocument)\b/.test(
        haystack,
      )
    ) {
      return 'office';
    }

    if (type.includes('pdf') || uri.includes('.pdf') || name.endsWith('.pdf')) {
      return 'google';
    }

    return 'google';
  }

  private toErrorMessage(error: unknown): string {
    if (error instanceof HttpErrorResponse) {
      if (error.status === 0) {
        return 'Could not reach the server. Check that the API is running.';
      }
      if (error.status === 404) {
        return 'Document not found.';
      }
      if (typeof error.error?.detail === 'string') {
        return error.error.detail;
      }
    }
    return 'Document could not be loaded. Please try again.';
  }
}
