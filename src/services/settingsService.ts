import { TVSettings } from "../types/tv";

export class SettingsService {
  private static baseUrl = 'http://localhost:8000';
  private static settings: TVSettings | null = null;

  static async getSettings(): Promise<TVSettings> {
    if (!this.settings) {
      await this.loadSettings();
    }
    return this.settings!;
  }

  static async loadSettings(): Promise<TVSettings> {
    try {
      const response = await fetch(`${this.baseUrl}/settings`);
      const data = await response.json();
      
      this.settings = {
        ipAddress: data.tv?.ip_address || '192.168.1.35',
        token: data.tv?.token || '',
        smartthingsToken: data.smartthings?.token || ''
      };
      
      return this.settings;
    } catch (error) {
      console.error('Failed to load settings:', error);
      // Fallback to default settings
      this.settings = {
        ipAddress: '192.168.1.35',
        token: '',
        smartthingsToken: ''
      };
      return this.settings;
    }
  }

  static async updateSettings(newSettings: Partial<TVSettings>): Promise<boolean> {
    try {
      const currentSettings = await this.getSettings();
      const updatedSettings = { ...currentSettings, ...newSettings };
      
      const backendSettings = {
        tv: {
          ip_address: updatedSettings.ipAddress,
          token: updatedSettings.token || null
        },
        smartthings: {
          token: updatedSettings.smartthingsToken || null
        }
      };

      const response = await fetch(`${this.baseUrl}/settings`, {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(backendSettings),
      });

      const result = await response.json();
      
      if (result.success) {
        this.settings = updatedSettings;
        return true;
      }
      
      return false;
    } catch (error) {
      console.error('Failed to update settings:', error);
      return false;
    }
  }
}
