export type ThemePreference = "system" | "light" | "dark";

export interface User {
  id: string;
  email: string;
  display_name: string;
  timezone: string;
  theme_preference: ThemePreference;
  is_active: boolean;
  created_at: string;
  updated_at?: string;
}

export interface LoginPayload {
  email: string;
  password: string;
}

export interface RegisterPayload {
  email: string;
  password: string;
  display_name: string;
  timezone?: string;
}

export interface UpdateProfilePayload {
  display_name?: string;
  timezone?: string;
  theme_preference?: ThemePreference;
}

export interface ChangePasswordPayload {
  current_password: string;
  new_password: string;
}

export interface DeleteAccountPayload {
  password: string;
  confirm_delete: boolean;
}
