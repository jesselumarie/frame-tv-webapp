import React from 'react';

interface TVControllerProps {
  connected: boolean;
  artMode: boolean;
  onConnect: () => void;
  onDisconnect: () => void;
  onToggleArtMode: () => void;
}

export const TVController: React.FC<TVControllerProps> = ({
  connected,
  artMode,
  onConnect,
  onDisconnect,
  onToggleArtMode
}) => {
  return (
    <div style={{
      display: 'flex',
      flexDirection: 'column',
      gap: '10px',
      padding: '20px',
      backgroundColor: '#ffffff',
      borderRadius: '8px',
      border: '1px solid #ddd'
    }}>
      <h3>🎛️ Controls</h3>

      <div style={{ display: 'flex', gap: '10px', flexWrap: 'wrap', alignItems: 'center' }}>
        {!connected ? (
          <button
            onClick={onConnect}
            style={{
              padding: '12px 20px',
              fontSize: '16px',
              border: 'none',
              borderRadius: '6px',
              backgroundColor: '#4CAF50',
              color: 'white',
              cursor: 'pointer'
            }}
          >
            🔌 Connect
          </button>
        ) : (
          <button
            onClick={onDisconnect}
            style={{
              padding: '12px 20px',
              fontSize: '16px',
              border: 'none',
              borderRadius: '6px',
              backgroundColor: '#f44336',
              color: 'white',
              cursor: 'pointer'
            }}
          >
            🔌 Disconnect
          </button>
        )}

        {connected && (
          <button
            onClick={onToggleArtMode}
            style={{
              padding: '12px 20px',
              fontSize: '16px',
              border: 'none',
              borderRadius: '6px',
              backgroundColor: artMode ? '#FF9800' : '#2196F3',
              color: 'white',
              cursor: 'pointer'
            }}
          >
            {artMode ? '📺 TV Mode' : '🎨 Art Mode'}
          </button>
        )}
      </div>
    </div>
  );
};
