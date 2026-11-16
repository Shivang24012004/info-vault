import { HttpErrorResponse } from '@angular/common/http';
import { Component, ElementRef, inject, output, signal, viewChild } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';

import { DocumentsService } from '../../services/documents.service';
import { DocumentResponse } from '../../types/document.types';

@Component({
  selector: 'app-upload-document-modal',
  imports: [ReactiveFormsModule],
  templateUrl: './upload-document-modal.html',
})
export class UploadDocumentModal {
  private readonly fb = inject(FormBuilder);
  private readonly documentsService = inject(DocumentsService);
  private readonly fileInput = viewChild<ElementRef<HTMLInputElement>>('fileInput');

  readonly closed = output<void>();
  readonly uploaded = output<DocumentResponse>();

  readonly selectedFile = signal<File | null>(null);
  readonly submitting = signal(false);
  readonly errorMessage = signal<string | null>(null);
  readonly isDragging = signal(false);

  readonly form = this.fb.nonNullable.group({
    name: ['', [Validators.required, Validators.maxLength(255)]],
  });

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

  onBrowseClick(): void {
    this.fileInput()?.nativeElement.click();
  }

  onFileSelected(event: Event): void {
    const input = event.target as HTMLInputElement;
    const file = input.files?.[0] ?? null;
    this.setFile(file);
  }

  onDragOver(event: DragEvent): void {
    event.preventDefault();
    this.isDragging.set(true);
  }

  onDragLeave(event: DragEvent): void {
    event.preventDefault();
    this.isDragging.set(false);
  }

  onDrop(event: DragEvent): void {
    event.preventDefault();
    this.isDragging.set(false);
    const file = event.dataTransfer?.files?.[0] ?? null;
    this.setFile(file);
  }

  clearFile(): void {
    if (this.submitting()) {
      return;
    }
    this.selectedFile.set(null);
    this.form.controls.name.setValue('');
    const input = this.fileInput()?.nativeElement;
    if (input) {
      input.value = '';
    }
  }

  submit(): void {
    this.form.markAllAsTouched();
    const file = this.selectedFile();
    if (!file || this.form.invalid || this.submitting()) {
      if (!file) {
        this.errorMessage.set('Choose a file to upload.');
      }
      return;
    }

    this.submitting.set(true);
    this.errorMessage.set(null);

    this.documentsService.uploadDocument(file, this.form.controls.name.value).subscribe({
      next: (document) => {
        this.submitting.set(false);
        this.uploaded.emit(document);
      },
      error: (error: unknown) => {
        this.submitting.set(false);
        this.errorMessage.set(this.toErrorMessage(error));
      },
    });
  }

  private setFile(file: File | null): void {
    this.errorMessage.set(null);
    this.selectedFile.set(file);
    if (file) {
      this.form.controls.name.setValue(file.name);
    }
  }

  private toErrorMessage(error: unknown): string {
    if (error instanceof HttpErrorResponse) {
      if (error.status === 409) {
        return 'This file is already in the vault.';
      }
      if (error.status === 0) {
        return 'Could not reach the server. Check that the API is running.';
      }
      if (typeof error.error?.detail === 'string') {
        return error.error.detail;
      }
    }
    if (error instanceof Error && error.message) {
      return error.message;
    }
    return 'Upload failed. Please try again.';
  }
}
