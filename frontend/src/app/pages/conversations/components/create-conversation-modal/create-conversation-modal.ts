import { HttpErrorResponse } from '@angular/common/http';
import { Component, inject, output, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';

import { ConversationsService } from '../../services/conversations.service';
import { ConversationResponse } from '../../types/conversation.types';

@Component({
  selector: 'app-create-conversation-modal',
  imports: [ReactiveFormsModule],
  templateUrl: './create-conversation-modal.html',
})
export class CreateConversationModal {
  private readonly fb = inject(FormBuilder);
  private readonly conversationsService = inject(ConversationsService);

  readonly closed = output<void>();
  readonly created = output<ConversationResponse>();

  readonly submitting = signal(false);
  readonly errorMessage = signal<string | null>(null);

  readonly form = this.fb.nonNullable.group({
    title: ['', [Validators.required, Validators.maxLength(255)]],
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

  submit(): void {
    this.form.markAllAsTouched();
    if (this.form.invalid || this.submitting()) {
      return;
    }

    this.submitting.set(true);
    this.errorMessage.set(null);

    this.conversationsService
      .createConversation({ title: this.form.controls.title.value.trim() })
      .subscribe({
        next: (conversation) => {
          this.submitting.set(false);
          this.created.emit(conversation);
        },
        error: (error: unknown) => {
          this.submitting.set(false);
          this.errorMessage.set(this.toErrorMessage(error));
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
    return 'Conversation could not be created. Please try again.';
  }
}
