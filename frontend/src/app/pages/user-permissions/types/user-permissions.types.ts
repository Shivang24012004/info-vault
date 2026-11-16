export interface PermissionCatalogItem {
  id: string;
  tenant_id: string;
  resource_type: string;
  resource_id: string;
  allowed_actions: string;
  permission_uri: string;
  created_at: string;
  updated_at: string;
}

export interface PermissionAssignmentPayload {
  assignment: Record<string, string[]>;
}

export interface UserPermissionResponse {
  id: string;
  user_id: string;
  tenant_id: string;
  permission_uri: string;
  created_at: string;
  updated_at: string;
}

export interface ListPermissionsParams {
  skip?: number;
  limit?: number;
}

/** Selectable permission option shown in the assign UI. */
export interface AssignablePermissionOption {
  permission_uri: string;
  label: string;
  description?: string;
  missing_from_catalog: boolean;
}

export type DocumentPermissionAction = 'read' | 'write' | '*';

export interface PermissionUrisCheckResponse {
  permission_uris: string[];
  count: number;
}
