import { HttpClient, HttpParams } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { Observable } from 'rxjs';

import { API_BASE_URL } from '../../../core/api/api.config';
import { AuthService } from '../../../core/auth/auth.service';
import { TenantContextService } from '../../../core/tenant/tenant-context.service';
import {
  ChatQueryPayload,
  ChatResponse,
  ConversationCreatePayload,
  ConversationResponse,
  ListChatsParams,
  ListConversationsParams,
  QueryStreamEvent,
} from '../types/conversation.types';

@Injectable({ providedIn: 'root' })
export class ConversationsService {
  private readonly http = inject(HttpClient);
  private readonly tenantContext = inject(TenantContextService);
  private readonly auth = inject(AuthService);

  listConversations(
    params: ListConversationsParams = {},
  ): Observable<ConversationResponse[]> {
    const tenantId = this.tenantContext.requireTenantId();
    let httpParams = new HttpParams();
    if (params.next_sequence_number !== undefined) {
      httpParams = httpParams.set(
        'next_sequence_number',
        String(params.next_sequence_number),
      );
    }
    if (params.limit !== undefined) {
      httpParams = httpParams.set('limit', String(params.limit));
    }
    return this.http.get<ConversationResponse[]>(
      `${API_BASE_URL}/tenants/${tenantId}/conversations`,
      { params: httpParams },
    );
  }

  createConversation(
    payload: ConversationCreatePayload,
  ): Observable<ConversationResponse> {
    const tenantId = this.tenantContext.requireTenantId();
    return this.http.post<ConversationResponse>(
      `${API_BASE_URL}/tenants/${tenantId}/conversations`,
      payload,
    );
  }

  deleteConversation(conversationId: string): Observable<void> {
    const tenantId = this.tenantContext.requireTenantId();
    return this.http.delete<void>(
      `${API_BASE_URL}/tenants/${tenantId}/conversations/${conversationId}`,
    );
  }

  listChats(
    conversationId: string,
    params: ListChatsParams = {},
  ): Observable<ChatResponse[]> {
    const tenantId = this.tenantContext.requireTenantId();
    let httpParams = new HttpParams();
    if (params.next_sequence_number !== undefined) {
      httpParams = httpParams.set(
        'next_sequence_number',
        String(params.next_sequence_number),
      );
    }
    if (params.limit !== undefined) {
      httpParams = httpParams.set('limit', String(params.limit));
    }
    return this.http.get<ChatResponse[]>(
      `${API_BASE_URL}/tenants/${tenantId}/conversations/${conversationId}/chats`,
      { params: httpParams },
    );
  }

  /**
   * Streams NDJSON events from POST /documents/query.
   * Uses fetch so the body can be read incrementally.
   */
  async streamQuery(
    payload: ChatQueryPayload,
    onEvent: (event: QueryStreamEvent) => void,
    signal?: AbortSignal,
  ): Promise<void> {
    const tenantId = this.tenantContext.requireTenantId();
    const token = this.auth.accessToken();
    if (!token) {
      throw new Error('Not signed in');
    }

    const response = await fetch(
      `${API_BASE_URL}/tenants/${tenantId}/documents/query`,
      {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify(payload),
        signal,
      },
    );

    if (!response.ok) {
      const detail = await response.text();
      throw new Error(detail || `Query failed (${response.status})`);
    }
    if (!response.body) {
      throw new Error('No response body from query stream');
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';

    while (true) {
      const { done, value } = await reader.read();
      if (done) {
        break;
      }
      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop() ?? '';
      for (const line of lines) {
        const trimmed = line.trim();
        if (!trimmed) {
          continue;
        }
        try {
          onEvent(JSON.parse(trimmed) as QueryStreamEvent);
        } catch {
          // skip malformed chunk
        }
      }
    }

    const trailing = buffer.trim();
    if (trailing) {
      try {
        onEvent(JSON.parse(trailing) as QueryStreamEvent);
      } catch {
        // ignore
      }
    }
  }
}
