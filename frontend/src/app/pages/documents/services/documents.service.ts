import { HttpClient, HttpParams } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { from, Observable, switchMap } from 'rxjs';

import { API_BASE_URL } from '../../../core/api/api.config';
import { TenantContextService } from '../../../core/tenant/tenant-context.service';
import {
  CloudinaryUploadResult,
  DocumentCreatePayload,
  DocumentResponse,
  DocumentUpdatePayload,
  ListDocumentsParams,
  SignedUploadUrl,
} from '../types/document.types';

@Injectable({ providedIn: 'root' })
export class DocumentsService {
  private readonly http = inject(HttpClient);
  private readonly tenantContext = inject(TenantContextService);

  listDocuments(params: ListDocumentsParams = {}): Observable<DocumentResponse[]> {
    const tenantId = this.tenantContext.requireTenantId();
    let httpParams = new HttpParams();

    if (params.skip !== undefined) {
      httpParams = httpParams.set('skip', String(params.skip));
    }
    if (params.limit !== undefined) {
      httpParams = httpParams.set('limit', String(params.limit));
    }

    return this.http.get<DocumentResponse[]>(
      `${API_BASE_URL}/tenants/${tenantId}/documents`,
      { params: httpParams },
    );
  }

  getDocument(documentId: string): Observable<DocumentResponse> {
    const tenantId = this.tenantContext.requireTenantId();
    return this.http.get<DocumentResponse>(
      `${API_BASE_URL}/tenants/${tenantId}/documents/${documentId}`,
    );
  }

  createSignedUrl(resourceType = 'auto'): Observable<SignedUploadUrl> {
    const tenantId = this.tenantContext.requireTenantId();
    const params = new HttpParams().set('resource_type', resourceType);
    return this.http.post<SignedUploadUrl>(
      `${API_BASE_URL}/tenants/${tenantId}/documents/signed-url`,
      {},
      { params },
    );
  }

  createDocument(payload: DocumentCreatePayload): Observable<DocumentResponse> {
    const tenantId = this.tenantContext.requireTenantId();
    return this.http.post<DocumentResponse>(
      `${API_BASE_URL}/tenants/${tenantId}/documents`,
      payload,
    );
  }

  updateDocument(
    documentId: string,
    payload: DocumentUpdatePayload,
  ): Observable<DocumentResponse> {
    const tenantId = this.tenantContext.requireTenantId();
    return this.http.patch<DocumentResponse>(
      `${API_BASE_URL}/tenants/${tenantId}/documents/${documentId}`,
      payload,
    );
  }

  /**
   * Create a placeholder document, upload via signed URL, then PATCH update.
   * Update changes the checksum, which queues document_change extraction/indexing.
   */
  uploadDocument(file: File, displayName: string): Observable<DocumentResponse> {
    const name = displayName.trim() || file.name;
    const sourceType = this.resolveSourceType(file);
    const provisionalChecksum = this.provisionalChecksum();

    return this.createDocument({
      name,
      source_type: sourceType,
      source_uri: 'pending://upload',
      size: file.size,
      checksum: provisionalChecksum,
    }).pipe(
      switchMap((created) =>
        this.createSignedUrl('auto').pipe(
          switchMap((signed) =>
            from(this.uploadToCloudinary(file, signed)).pipe(
              switchMap((cloudinary) =>
                from(this.sha256Hex(file)).pipe(
                  switchMap((checksum) =>
                    this.updateDocument(created.id, {
                      name,
                      source_type: sourceType,
                      source_uri: cloudinary.secure_url,
                      size: file.size,
                      checksum,
                    }),
                  ),
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }

  private provisionalChecksum(): string {
    return `pending${crypto.randomUUID().replaceAll('-', '')}`.slice(0, 64);
  }

  private async uploadToCloudinary(
    file: File,
    signed: SignedUploadUrl,
  ): Promise<CloudinaryUploadResult> {
    const body = new FormData();
    body.append('file', file);
    body.append('api_key', signed.api_key);
    body.append('timestamp', String(signed.timestamp));
    body.append('upload_preset', signed.upload_preset);
    body.append('signature', signed.signature);

    const response = await fetch(signed.url, {
      method: 'POST',
      body,
    });

    if (!response.ok) {
      throw new Error('File upload failed');
    }

    return (await response.json()) as CloudinaryUploadResult;
  }

  private async sha256Hex(file: File): Promise<string> {
    const buffer = await file.arrayBuffer();
    const digest = await crypto.subtle.digest('SHA-256', buffer);
    return [...new Uint8Array(digest)]
      .map((byte) => byte.toString(16).padStart(2, '0'))
      .join('');
  }

  private resolveSourceType(file: File): string {
    if (file.type) {
      return file.type.slice(0, 255);
    }
    const extension = file.name.includes('.')
      ? file.name.split('.').pop()?.toLowerCase()
      : null;
    return extension || 'file';
  }
}
