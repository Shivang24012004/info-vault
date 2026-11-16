export interface PersonResponse {
  id: string;
  email: string;
  first_name: string;
  last_name: string;
  tenant_id: string;
  created_at: string;
  updated_at: string;
}

export interface ListPeopleParams {
  skip?: number;
  limit?: number;
}

export interface PersonCreatePayload {
  email: string;
  password?: string | null;
  first_name: string;
  last_name: string;
}
