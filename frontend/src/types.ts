export interface UserInfo { username: string; role: string; token: string; }
export interface ConfigItem {
  id?: number; page_key: string; title: string; category: string;
  config_json: string; status: string; updated_at?: string;
}
