import { DatePipe } from '@angular/common';
import { HttpErrorResponse } from '@angular/common/http';
import { Component, computed, effect, inject, signal } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { PdfViewerComponent, PDFDocumentProxy } from 'ng2-pdf-viewer';
import { map } from 'rxjs';

import { TenantContextService } from '../../../core/tenant/tenant-context.service';
import { DocumentsService } from '../../documents/services/documents.service';
import { DocumentResponse } from '../../documents/types/document.types';

@Component({
  selector: 'app-document-detail-page',
  imports: [PdfViewerComponent, RouterLink, DatePipe],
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

    .document-viewer ::ng-deep .ng2-pdf-viewer-container {
      overflow: auto;
      position: absolute;
      inset: 0;
      background: #f5f5f5;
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
  readonly pdfLoading = signal(false);
  readonly pdfError = signal<string | null>(null);

  readonly page = signal(1);
  readonly totalPages = signal(0);
  readonly zoom = signal(1);
  readonly rotation = signal(0);

  readonly zoomPercent = computed(() => Math.round(this.zoom() * 100));

  readonly isPreviewable = computed(() => {
    const doc = this.document();
    if (!doc?.source_uri || doc.source_uri.startsWith('pending://')) {
      return false;
    }
    return this.isPdfDocument(doc);
  });

  readonly canOpenSource = computed(() => {
    const uri = this.document()?.source_uri;
    return Boolean(uri && !uri.startsWith('pending://'));
  });

  constructor() {
    effect(() => {
      const id = this.documentId();
      if (id) {
        this.loadDocument(id);
      }
    });
  }

  onPdfLoad(pdf: PDFDocumentProxy): void {
    this.totalPages.set(pdf.numPages);
    this.pdfLoading.set(false);
    this.pdfError.set(null);
    if (this.page() > pdf.numPages) {
      this.page.set(1);
    }
  }

  onPdfError(): void {
    this.pdfLoading.set(false);
    this.pdfError.set('This PDF could not be previewed. Try opening the original file.');
  }

  onPageChange(page: number): void {
    this.page.set(page);
  }

  previousPage(): void {
    this.page.update((current) => Math.max(1, current - 1));
  }

  nextPage(): void {
    this.page.update((current) => Math.min(this.totalPages() || current + 1, current + 1));
  }

  zoomIn(): void {
    this.zoom.update((current) => Math.min(3, Number((current + 0.1).toFixed(1))));
  }

  zoomOut(): void {
    this.zoom.update((current) => Math.max(0.5, Number((current - 0.1).toFixed(1))));
  }

  resetZoom(): void {
    this.zoom.set(1);
  }

  rotate(): void {
    this.rotation.update((current) => (current + 90) % 360);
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
    this.pdfError.set(null);
    this.document.set(null);
    this.page.set(1);
    this.totalPages.set(0);
    this.zoom.set(1);
    this.rotation.set(0);

    this.documentsService.getDocument(documentId).subscribe({
      next: (document) => {
        this.document.set(document);
        this.loading.set(false);
        this.pdfLoading.set(this.isPdfDocument(document) && !document.source_uri.startsWith('pending://'));
      },
      error: (error: unknown) => {
        this.document.set(null);
        this.loading.set(false);
        this.pdfLoading.set(false);
        this.error.set(this.toErrorMessage(error));
      },
    });
  }

  private isPdfDocument(document: DocumentResponse): boolean {
    const type = document.source_type.toLowerCase();
    const uri = document.source_uri.toLowerCase();
    return type.includes('pdf') || uri.includes('.pdf');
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
