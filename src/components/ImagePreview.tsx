import React from 'react';

interface ImagePreviewProps {
  imageUrl: string;
  imageName: string;
}

export const ImagePreview: React.FC<ImagePreviewProps> = ({ imageUrl, imageName }) => {
  return (
    <div style={{
      padding: '20px',
      backgroundColor: '#ffffff',
      borderRadius: '8px',
      border: '1px solid #ddd',
      marginBottom: '20px'
    }}>
      <h3>📺 Frame TV Preview</h3>
      
      <div style={{
        position: 'relative',
        width: '100%',
        maxWidth: '600px',
        margin: '0 auto',
        backgroundColor: '#2d2d2d',
        borderRadius: '12px',
        padding: '15px',
        boxShadow: '0 4px 20px rgba(0,0,0,0.3)'
      }}>
        {/* Frame TV Bezel */}
        <div style={{
          position: 'relative',
          backgroundColor: '#1a1a1a',
          borderRadius: '8px',
          padding: '8px',
          border: '2px solid #333'
        }}>
          {/* Screen */}
          <div style={{
            position: 'relative',
            width: '100%',
            paddingBottom: '56.25%', // 16:9 aspect ratio
            backgroundColor: '#000',
            borderRadius: '4px',
            overflow: 'hidden'
          }}>
            <img
              src={imageUrl}
              alt={imageName}
              style={{
                position: 'absolute',
                top: '0',
                left: '0',
                width: '100%',
                height: '100%',
                objectFit: 'cover'
              }}
            />
          </div>
        </div>
        
        {/* Frame TV Brand Label */}
        <div style={{
          position: 'absolute',
          bottom: '5px',
          right: '15px',
          fontSize: '10px',
          color: '#666',
          fontFamily: 'monospace'
        }}>
          SAMSUNG
        </div>
      </div>
      
      <p style={{ 
        textAlign: 'center', 
        marginTop: '15px',
        fontSize: '14px',
        color: '#666'
      }}>
        🎨 {imageName}
      </p>
    </div>
  );
};