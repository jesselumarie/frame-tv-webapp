export interface TVSettings {
  ipAddress: string;
  token?: string;
  smartthingsToken?: string;
}

export interface TVStatus {
  connected: boolean;
  artMode: boolean;
  currentImage?: string;
}

export interface ArtImage {
  id: string;
  name: string;
  url: string;
  thumbnail?: string;
  selected: boolean;
  type?: string;
  is_built_in?: boolean;
  metadata?: any;
}

export interface TVResponse {
  success: boolean;
  message?: string;
  data?: any;
}