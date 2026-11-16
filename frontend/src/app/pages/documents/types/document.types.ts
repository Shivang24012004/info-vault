export interface DocumentResponse {
  id: string;
  tenant_id: string;
  name: string;
  source_type: string;
  source_uri: string;
  size: number;
  checksum: string;
  created_at: string;
  updated_at: string;
}

export interface ListDocumentsParams {
  skip?: number;
  limit?: number;
}

export interface SignedUploadUrl {
  url: string;
  api_key: string;
  timestamp: number;
  upload_preset: string;
  signature: string;
}

export interface DocumentCreatePayload {
  name: string;
  source_type: string;
  source_uri: string;
  size: number;
  checksum: string;
}

export interface DocumentUpdatePayload {
  name?: string;
  source_type?: string;
  source_uri?: string;
  size?: number;
  checksum?: string;
}

export interface CloudinaryUploadResult {
  secure_url: string;
  public_id?: string;
  resource_type?: string;
  format?: string;
  bytes?: number;
}
