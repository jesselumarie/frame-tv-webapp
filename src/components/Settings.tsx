import React, { useState, useEffect } from 'react';
import { SettingsService } from '../services/settingsService';
import { TVSettings } from '../types/tv';

interface SettingsProps {
  onSettingsChange: () => void;
}

export const Settings: React.FC<SettingsProps> = ({ onSettingsChange }) => {
  const [settings, setSettings] = useState<TVSettings>({
    ipAddress: '192.168.1.35',
    token: '',
    smartthingsToken: ''
  });
  const [showSettings, setShowSettings] = useState(false);

  useEffect(() => {
    loadSettings();
  }, []);

  const loadSettings = async () => {
    try {
      const loadedSettings = await SettingsService.getSettings();
      setSettings(loadedSettings);
    } catch (error) {
      console.error('Failed to load settings:', error);
    }
  };

  const handleSettingChange = async (key: keyof TVSettings, value: string) => {
    const newSettings = { ...settings, [key]: value };
    setSettings(newSettings);
    
    try {
      await SettingsService.updateSettings(newSettings);
      onSettingsChange();
    } catch (error) {
      console.error('Failed to update settings:', error);
    }
  };

  if (!showSettings) {
    return (
      <div style={{
        padding: '20px',
        backgroundColor: '#ffffff',
        borderRadius: '8px',
        border: '1px solid #ddd',
        marginBottom: '20px'
      }}>
        <button
          onClick={() => setShowSettings(true)}
          style={{
            padding: '10px 15px',
            fontSize: '14px',
            border: 'none',
            borderRadius: '6px',
            backgroundColor: '#2196F3',
            color: 'white',
            cursor: 'pointer'
          }}
        >
          ⚙️ Settings
        </button>
      </div>
    );
  }

  return (
    <div style={{
      padding: '20px',
      backgroundColor: '#ffffff',
      borderRadius: '8px',
      border: '1px solid #ddd',
      marginBottom: '20px'
    }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '15px' }}>
        <h3>⚙️ TV Settings</h3>
        <button
          onClick={() => setShowSettings(false)}
          style={{
            padding: '8px 12px',
            fontSize: '12px',
            border: 'none',
            borderRadius: '4px',
            backgroundColor: '#666',
            color: 'white',
            cursor: 'pointer'
          }}
        >
          ✕ Close
        </button>
      </div>

      <div style={{ display: 'grid', gap: '15px' }}>
        <div>
          <label style={{ display: 'block', marginBottom: '5px', fontWeight: 'bold' }}>
            📡 TV IP Address:
          </label>
          <input
            type="text"
            value={settings.ipAddress}
            onChange={(e) => handleSettingChange('ipAddress', e.target.value)}
            placeholder="192.168.1.35"
            style={{
              width: '100%',
              padding: '8px',
              border: '1px solid #ddd',
              borderRadius: '4px',
              fontFamily: 'monospace'
            }}
          />
        </div>

        <div>
          <label style={{ display: 'block', marginBottom: '5px', fontWeight: 'bold' }}>
            🔑 WebSocket Token (Optional):
          </label>
          <input
            type="text"
            value={settings.token || ''}
            onChange={(e) => handleSettingChange('token', e.target.value)}
            placeholder="Leave empty for auto-generation"
            style={{
              width: '100%',
              padding: '8px',
              border: '1px solid #ddd',
              borderRadius: '4px',
              fontFamily: 'monospace',
              fontSize: '12px'
            }}
          />
          <div style={{
            fontSize: '11px',
            color: '#666',
            marginTop: '4px',
            fontStyle: 'italic'
          }}>
            WebSocket token will be auto-generated and saved on first connection if left empty
          </div>
        </div>

        <div>
          <label style={{ display: 'block', marginBottom: '5px', fontWeight: 'bold' }}>
            🌐 SmartThings Personal Access Token (Optional):
          </label>
          <input
            type="text"
            value={settings.smartthingsToken || ''}
            onChange={(e) => handleSettingChange('smartthingsToken', e.target.value)}
            placeholder="Enter SmartThings PAT for enhanced functionality"
            style={{
              width: '100%',
              padding: '8px',
              border: '1px solid #ddd',
              borderRadius: '4px',
              fontFamily: 'monospace',
              fontSize: '12px'
            }}
          />
          <div style={{
            fontSize: '11px',
            color: '#666',
            marginTop: '4px',
            fontStyle: 'italic'
          }}>
            SmartThings PAT enables power control, volume, and enhanced reliability. 
            <a href="https://account.smartthings.com/tokens" target="_blank" rel="noopener noreferrer" style={{ color: '#2196F3' }}>
              Get PAT here
            </a>
          </div>
        </div>

        <div style={{
          padding: '10px',
          backgroundColor: '#f0f8ff',
          border: '1px solid #2196F3',
          borderRadius: '4px',
          fontSize: '12px',
          color: '#1565C0'
        }}>
          💡 <strong>Hybrid Connection:</strong> This app uses both SmartThings REST API (for power/volume) 
          and WebSocket (for art mode). SmartThings PAT provides enhanced reliability and power control. 
          WebSocket handles art mode and images. Accept the pairing request on your TV screen for WebSocket. 
          Make sure your TV is on and connected to the same network.
        </div>
      </div>
    </div>
  );
};