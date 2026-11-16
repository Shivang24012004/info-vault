export interface TenantResponse {
  id: string;
  name: string;
  label: string;
  preference: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
}
