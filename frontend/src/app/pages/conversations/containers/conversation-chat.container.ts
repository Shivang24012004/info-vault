import { HttpErrorResponse } from '@angular/common/http';
import {
  Component,
  ElementRef,
  inject,
  OnDestroy,
  OnInit,
  signal,
  viewChild,
} from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { map } from 'rxjs';

import { TenantContextService } from '../../../core/tenant/tenant-context.service';
import { MarkdownPipe } from '../../../shared/pipes/markdown.pipe';
import { ConversationsService } from '../services/conversations.service';
import { ChatResponse, QueryStreamEvent } from '../types/conversation.types';

interface DisplayMessage {
  id: string;
  source: 'user' | 'system';
  message: string;
  sequence_number: number;
  pending?: boolean;
  references?: Reference[];
}

interface Reference {
  document_id: string;
  page_number: number;
}

@Component({
  selector: 'app-conversation-chat-page',
  imports: [FormsModule, RouterLink, MarkdownPipe],
  templateUrl: './conversation-chat.container.html',
})
export class ConversationChatContainer implements OnInit, OnDestroy {
  private readonly route = inject(ActivatedRoute);
  private readonly tenantContext = inject(TenantContextService);
  private readonly conversationsService = inject(ConversationsService);
  private readonly messagesEnd = viewChild<ElementRef<HTMLElement>>('messagesEnd');

  readonly tenantId = this.tenantContext.tenantId;
  readonly conversationId = toSignal(
    this.route.paramMap.pipe(map((params) => params.get('conversationId'))),
    { initialValue: this.route.snapshot.paramMap.get('conversationId') },
  );

  readonly messages = signal<DisplayMessage[]>([]);
  readonly loading = signal(true);
  readonly sending = signal(false);
  readonly error = signal<string | null>(null);
  readonly draft = signal('');
  readonly statusLabel = signal<string | null>(null);

  private readonly pageSize = 50;
  private streamAbort: AbortController | null = null;

  ngOnInit(): void {
    this.loadMessages();
  }

  ngOnDestroy(): void {
    this.streamAbort?.abort();
  }

  submit(): void {
    const conversationId = this.conversationId();
    const query = this.draft().trim();
    if (!conversationId || !query || this.sending()) {
      return;
    }

    this.error.set(null);
    this.sending.set(true);
    this.statusLabel.set('Starting…');
    this.draft.set('');

    const lastSeq =
      this.messages().length > 0
        ? Math.max(...this.messages().map((item) => item.sequence_number))
        : 0;
    const userTempId = `local-user-${Date.now()}`;
    const systemTempId = `local-system-${Date.now()}`;

    this.messages.update((current) => [
      ...current,
      {
        id: userTempId,
        source: 'user',
        message: query,
        sequence_number: lastSeq + 1,
      },
      {
        id: systemTempId,
        source: 'system',
        message: '',
        sequence_number: lastSeq + 2,
        pending: true,
      },
    ]);
    this.scrollToBottom();

    this.streamAbort?.abort();
    this.streamAbort = new AbortController();

    void this.conversationsService
      .streamQuery(
        { conversation_id: conversationId, query },
        (event) => this.onStreamEvent(systemTempId, event),
        this.streamAbort.signal,
      )
      .then(() => {
        this.sending.set(false);
        this.statusLabel.set(null);
        this.messages.update((current) =>
          current.map((item) =>
            item.id === systemTempId ? { ...item, pending: false } : item,
          ),
        );
      })
      .catch((error: unknown) => {
        if (error instanceof DOMException && error.name === 'AbortError') {
          return;
        }
        this.sending.set(false);
        this.statusLabel.set(null);
        this.error.set(this.toErrorMessage(error));
        this.messages.update((current) =>
          current.map((item) =>
            item.id === systemTempId
              ? {
                  ...item,
                  pending: false,
                  message:
                    item.message || 'Something went wrong generating a reply.',
                }
              : item,
          ),
        );
      });
  }

  private onStreamEvent(systemTempId: string, event: QueryStreamEvent): void {
    if (event.type === 'status' && typeof event['stage'] === 'string') {
      this.statusLabel.set(this.formatStage(event['stage']));
      return;
    }
    if (event.type === 'matches' && Array.isArray(event.chunks)) {
      const seen = new Set<string>();
      const references: Reference[] = [];
      for (const chunk of event.chunks) {
        if (seen.has(chunk['document_id'])) {
          continue;
        }
        seen.add(chunk['document_id']);
        references.push({
          document_id: chunk['document_id'],
          page_number: chunk['page_number'],
        });
      }

      this.messages.update((current) =>
        current.map((item) =>
          item.id === systemTempId ? { ...item, references } : item,
        ),
      );
      return;
    }
    if (event.type === 'token' && typeof event['content'] === 'string') {
      const token = event['content'];
      this.messages.update((current) =>
        current.map((item) =>
          item.id === systemTempId
            ? { ...item, message: item.message + token, pending: true }
            : item,
        ),
      );
      this.scrollToBottom();
      return;
    }
    if (event.type === 'answer' && typeof event['content'] === 'string') {
      const content = event['content'];
      this.messages.update((current) =>
        current.map((item) =>
          item.id === systemTempId
            ? { ...item, message: content, pending: false }
            : item,
        ),
      );
      this.scrollToBottom();
      return;
    }
    if (event.type === 'error' && typeof event['content'] === 'string') {
      this.error.set(event['content']);
      return;
    }
    if (event.type === 'done') {
      this.statusLabel.set(null);
    }
  }

  private loadMessages(): void {
    const conversationId = this.conversationId();
    if (!conversationId) {
      this.loading.set(false);
      this.error.set('Conversation not found.');
      return;
    }

    this.loading.set(true);
    this.error.set(null);
    this.fetchAllPages(conversationId, 0, []);
  }

  /** Walk ascending pages so the UI ends on the latest messages. */
  private fetchAllPages(
    conversationId: string,
    nextSequence: number,
    accumulated: ChatResponse[],
  ): void {
    this.conversationsService
      .listChats(conversationId, {
        next_sequence_number: nextSequence,
        limit: this.pageSize,
      })
      .subscribe({
        next: (chats) => {
          const nextAccumulated = [...accumulated, ...chats];
          if (chats.length >= this.pageSize && nextAccumulated.length < 500) {
            const maxSeq = Math.max(...chats.map((chat) => chat.sequence_number));
            this.fetchAllPages(conversationId, maxSeq + 1, nextAccumulated);
            return;
          }
          this.messages.set(nextAccumulated.map((chat) => this.toDisplay(chat)));
          this.loading.set(false);
          queueMicrotask(() => this.scrollToBottom());
        },
        error: (error: unknown) => {
          this.loading.set(false);
          this.error.set(this.toErrorMessage(error));
        },
      });
  }

  private toDisplay(chat: ChatResponse): DisplayMessage {
    return {
      id: chat.id,
      source: chat.source,
      message: chat.message,
      sequence_number: chat.sequence_number,
    };
  }

  private scrollToBottom(): void {
    const el = this.messagesEnd()?.nativeElement;
    el?.scrollIntoView({ behavior: 'smooth', block: 'end' });
  }

  private formatStage(stage: string): string {
    switch (stage) {
      case 'expanding':
        return 'Expanding your question…';
      case 'retrieving':
        return 'Searching documents…';
      case 'generating':
        return 'Writing an answer…';
      default:
        return stage;
    }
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
    if (error instanceof Error && error.message) {
      return error.message;
    }
    return 'Something went wrong. Please try again.';
  }
}
