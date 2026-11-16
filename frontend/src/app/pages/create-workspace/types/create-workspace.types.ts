export interface AdminCreatePayload {
  email: string;
  password: string;
  first_name: string;
  last_name: string;
}

export interface TenantCreatePayload {
  name: string;
  label: string;
  preference: Record<string, unknown> | null;
  admin: AdminCreatePayload;
}

export interface TenantProvisioningResponse {
  id: string;
  status: string;
  message: string;
}

export interface TenantStepValue {
  label: string;
  name: string;
  preferenceJson: string;
}

export interface AdminStepValue {
  first_name: string;
  last_name: string;
  email: string;
  password: string;
  confirm_password: string;
}
