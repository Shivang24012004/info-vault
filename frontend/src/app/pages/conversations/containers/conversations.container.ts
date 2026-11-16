import { DatePipe } from '@angular/common';
import { HttpErrorResponse } from '@angular/common/http';
import { Component, inject, OnInit, signal } from '@angular/core';
import { Router } from '@angular/router';

import { TenantContextService } from '../../../core/tenant/tenant-context.service';
import { PaginatedListView } from '../../../shared/components/paginated-list-view/paginated-list-view';
import { CreateConversationModal } from '../components/create-conversation-modal/create-conversation-modal';
import { ConversationsService } from '../services/conversations.service';
import { ConversationResponse } from '../types/conversation.types';

@Component({
  selector: 'app-conversations-page',
  imports: [PaginatedListView, DatePipe, CreateConversationModal],
  templateUrl: './conversations.container.html',
})
export class ConversationsContainer implements OnInit {
  private readonly conversationsService = inject(ConversationsService);
  private readonly tenantContext = inject(TenantContextService);
  private readonly router = inject(Router);

  readonly conversations = signal<ConversationResponse[]>([]);
  readonly page = signal(1);
  readonly pageSize = 20;
  readonly loading = signal(false);
  readonly error = signal<string | null>(null);
  readonly createOpen = signal(false);

  /** Cursor for each page index (0-based): page 1 uses 0. */
  private readonly pageCursors: number[] = [0];

  readonly conversationRoute = (conversation: ConversationResponse) => [
    '/t',
    this.tenantContext.requireTenantId(),
    'conversations',
    conversation.id,
  ];

  ngOnInit(): void {
    this.loadConversations(this.page());
  }

  onPageChange(page: number): void {
    this.page.set(page);
    this.loadConversations(page);
  }

  onCreateClick(): void {
    this.createOpen.set(true);
  }

  onCreateClosed(): void {
    this.createOpen.set(false);
  }

  onCreated(conversation: ConversationResponse): void {
    this.createOpen.set(false);
    void this.router.navigate(this.conversationRoute(conversation));
  }

  private loadConversations(page: number): void {
    this.loading.set(true);
    this.error.set(null);

    const cursor = this.pageCursors[page - 1] ?? 0;

    this.conversationsService
      .listConversations({
        next_sequence_number: cursor,
        limit: this.pageSize,
      })
      .subscribe({
        next: (conversations) => {
          this.conversations.set(conversations);
          if (conversations.length > 0) {
            const oldest = Math.min(
              ...conversations.map((item) => item.sequence_number),
            );
            this.pageCursors[page] = oldest;
          }
          this.loading.set(false);
        },
        error: (error: unknown) => {
          this.conversations.set([]);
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
    return 'Conversations could not be loaded. Please try again.';
  }
}
