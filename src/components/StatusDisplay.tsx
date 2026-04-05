import React from 'react';
import { TVStatus } from '../types/tv';

interface StatusDisplayProps {
  status: TVStatus;
  connecting: boolean;
}

export const StatusDisplay: React.FC<StatusDisplayProps> = ({ status, connecting }) => {
  const getConnectionIcon = () => {
    if (connecting) return '🟡';
    return status.connected ? '🟢' : '🔴';
  };

  const getConnectionText = () => {
    if (connecting) return 'Connecting...';
    return status.connected ? 'Connected' : 'Disconnected';
  };

  const getArtModeIcon = () => {
    return status.artMode ? '🎨' : '📺';
  };

  return (
    <div style={{ 
      padding: '20px', 
      backgroundColor: '#f0f0f0', 
      borderRadius: '8px', 
      marginBottom: '20px',
      textAlign: 'center'
    }}>
      <h2>📱 Frame TV Controller</h2>
      <div style={{ fontSize: '24px', margin: '10px 0' }}>
        {getConnectionIcon()} {getConnectionText()}
      </div>
      {status.connected && (
        <div style={{ fontSize: '20px', margin: '10px 0' }}>
          {getArtModeIcon()} {status.artMode ? 'Art Mode' : 'TV Mode'}
        </div>
      )}
      {status.currentImage && (
        <div style={{ fontSize: '16px', margin: '10px 0' }}>
          🖼️ Current: {status.currentImage}
        </div>
      )}
    </div>
  );
};