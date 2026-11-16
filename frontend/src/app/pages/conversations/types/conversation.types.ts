export interface ConversationResponse {
  id: string;
  tenant_id: string;
  user_id: string;
  sequence_number: number;
  title: string;
  created_at: string;
  updated_at: string;
}

export interface ConversationCreatePayload {
  title: string;
}

export interface ListConversationsParams {
  next_sequence_number?: number;
  limit?: number;
}

export type ChatSource = 'user' | 'system';

export interface ChatResponse {
  id: string;
  tenant_id: string;
  conversation_id: string;
  sequence_number: number;
  source: ChatSource;
  message: string;
  created_at: string;
  updated_at: string;
}

export interface ListChatsParams {
  next_sequence_number?: number;
  limit?: number;
}

export interface ChatQueryPayload {
  conversation_id: string;
  query: string;
}

export type QueryStreamEvent =
  | { type: 'started'; query: string }
  | { type: 'status'; stage: string; query_index?: number; query?: string }
  | { type: 'expansion'; original_query: string; search_queries: string[] }
  | { type: 'matches'; count: number; chunks: unknown[] }
  | { type: 'answer'; content: string }
  | { type: 'token'; content: string }
  | { type: 'error'; content: string }
  | { type: 'done' }
  | { type: string; [key: string]: unknown };
