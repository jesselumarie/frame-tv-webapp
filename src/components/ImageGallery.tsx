import React from 'react';
import { ArtImage } from '../types/tv';

interface ImageGalleryProps {
  images: ArtImage[];
  onImageSelect: (imageId: string) => void;
  onImageDelete: (imageId: string) => void;
  onImagePreview: (image: ArtImage) => void;
}

// Generate thumbnail URL directly - no need to fetch, just construct the URL
const getThumbnailUrl = (imageId: string) => `http://localhost:8000/art/thumbnail/${imageId}`;

export const ImageGallery: React.FC<ImageGalleryProps> = ({
  images,
  onImageSelect,
  onImageDelete,
  onImagePreview
}) => {
  if (images.length === 0) {
    return (
      <div style={{
        padding: '20px',
        backgroundColor: '#ffffff',
        borderRadius: '8px',
        border: '1px solid #ddd',
        textAlign: 'center'
      }}>
        <h3>🖼️ Art Gallery</h3>
        <div style={{ fontSize: '48px', margin: '20px 0' }}>🎨</div>
        <p style={{ color: '#666', fontSize: '16px' }}>
          No art collection found. Check your TV connection and ensure art mode is supported.
        </p>
      </div>
    );
  }

  return (
    <div style={{
      padding: '20px',
      backgroundColor: '#ffffff',
      borderRadius: '8px',
      border: '1px solid #ddd'
    }}>
      <h3>🖼️ Art Gallery ({images.length})</h3>
      
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fill, minmax(200px, 1fr))',
        gap: '15px',
        marginTop: '15px'
      }}>
        {images.map((image) => (
          <div
            key={image.id}
            style={{
              position: 'relative',
              border: image.selected ? '3px solid #4CAF50' : '1px solid #ddd',
              borderRadius: '8px',
              overflow: 'hidden',
              backgroundColor: '#f9f9f9'
            }}
          >
            {/* Image Thumbnail */}
            <div style={{
              width: '100%',
              paddingBottom: '56.25%', // 16:9 aspect ratio
              position: 'relative',
              backgroundColor: '#eee'
            }}>
              <img
                src={getThumbnailUrl(image.id)}
                alt={image.name}
                style={{
                  position: 'absolute',
                  top: '0',
                  left: '0',
                  width: '100%',
                  height: '100%',
                  objectFit: 'cover',
                  cursor: 'pointer'
                }}
                onClick={() => onImagePreview(image)}
                onError={(e) => {
                  // On error, hide image and show fallback
                  e.currentTarget.style.display = 'none';
                  const parent = e.currentTarget.parentElement;
                  if (parent && !parent.querySelector('.fallback-icon')) {
                    const fallback = document.createElement('div');
                    fallback.className = 'fallback-icon';
                    fallback.style.cssText = `
                      position: absolute;
                      top: 0;
                      left: 0;
                      width: 100%;
                      height: 100%;
                      display: flex;
                      flex-direction: column;
                      align-items: center;
                      justify-content: center;
                      font-size: 48px;
                      background-color: ${image.is_built_in ? '#e3f2fd' : '#f3e5f5'};
                      color: ${image.is_built_in ? '#1976d2' : '#7b1fa2'};
                      cursor: pointer;
                    `;
                    fallback.innerHTML = `
                      ${image.is_built_in ? '🖼️' : '📤'}
                      <div style="font-size: 12px; margin-top: 8px;">${image.is_built_in ? 'Samsung Art' : 'Uploaded'}</div>
                    `;
                    fallback.onclick = () => onImagePreview(image);
                    parent.appendChild(fallback);
                  }
                }}
              />
            </div>
            
            {/* Image Info */}
            <div style={{ padding: '10px' }}>
              <p style={{
                margin: '0 0 5px 0',
                fontSize: '14px',
                fontWeight: image.selected ? 'bold' : 'normal',
                color: image.selected ? '#4CAF50' : '#333',
                overflow: 'hidden',
                textOverflow: 'ellipsis',
                whiteSpace: 'nowrap'
              }}>
                {image.selected ? '✅ ' : '🖼️ '}{image.name}
              </p>
              
              {/* Image Type Badge */}
              <div style={{
                fontSize: '10px',
                color: '#666',
                marginBottom: '8px'
              }}>
                {image.is_built_in ? (
                  <span style={{
                    backgroundColor: '#e3f2fd',
                    color: '#1976d2',
                    padding: '2px 6px',
                    borderRadius: '10px',
                    fontSize: '10px'
                  }}>
                    📱 Samsung Built-in
                  </span>
                ) : (
                  <span style={{
                    backgroundColor: '#f3e5f5',
                    color: '#7b1fa2',
                    padding: '2px 6px',
                    borderRadius: '10px',
                    fontSize: '10px'
                  }}>
                    📤 Uploaded
                  </span>
                )}
              </div>
              
              {/* Action Buttons */}
              <div style={{
                display: 'flex',
                gap: '5px',
                justifyContent: 'space-between'
              }}>
                <button
                  onClick={() => onImageSelect(image.id)}
                  style={{
                    flex: 1,
                    padding: '6px 12px',
                    fontSize: '12px',
                    border: 'none',
                    borderRadius: '4px',
                    backgroundColor: image.selected ? '#FF9800' : '#4CAF50',
                    color: 'white',
                    cursor: 'pointer'
                  }}
                >
                  {image.selected ? '📺 Deselect' : '🎨 Select'}
                </button>

                {!image.is_built_in && (
                  <button
                    onClick={() => onImageDelete(image.id)}
                    style={{
                      padding: '6px 8px',
                      fontSize: '12px',
                      border: 'none',
                      borderRadius: '4px',
                      backgroundColor: '#f44336',
                      color: 'white',
                      cursor: 'pointer'
                    }}
                  >
                    🗑️
                  </button>
                )}
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};