import React, { useState, useRef, useEffect, useCallback } from 'react';
import { ImageService } from '../services/imageService';

interface CropRegion {
  x: number;
  y: number;
  width: number;
  height: number;
}

interface ImageCropperProps {
  file: File;
  onCropComplete: (croppedFile: File) => void;
  onCancel: () => void;
}

export const ImageCropper: React.FC<ImageCropperProps> = ({
  file,
  onCropComplete,
  onCancel,
}) => {
  const [imageUrl, setImageUrl] = useState<string>('');
  const [imageSize, setImageSize] = useState({ width: 0, height: 0 });
  const [displayedImageSize, setDisplayedImageSize] = useState({ width: 0, height: 0 });
  const [cropRegion, setCropRegion] = useState<CropRegion>({ x: 0, y: 0, width: 100, height: 100 });
  const [isDragging, setIsDragging] = useState(false);
  const [dragStart, setDragStart] = useState({ x: 0, y: 0 });
  const [cropStart, setCropStart] = useState({ x: 0, y: 0 });
  const [processing, setProcessing] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);
  const imageRef = useRef<HTMLImageElement>(null);

  // Load image and calculate default crop
  useEffect(() => {
    const url = URL.createObjectURL(file);
    setImageUrl(url);

    const img = new Image();
    img.onload = () => {
      setImageSize({ width: img.width, height: img.height });
      const defaultCrop = ImageService.calculateDefaultCrop(img.width, img.height);
      setCropRegion(defaultCrop);
    };
    img.src = url;

    return () => URL.revokeObjectURL(url);
  }, [file]);

  // Track displayed image size
  useEffect(() => {
    const updateDisplayedSize = () => {
      if (imageRef.current) {
        setDisplayedImageSize({
          width: imageRef.current.offsetWidth,
          height: imageRef.current.offsetHeight,
        });
      }
    };

    updateDisplayedSize();
    window.addEventListener('resize', updateDisplayedSize);
    return () => window.removeEventListener('resize', updateDisplayedSize);
  }, [imageUrl]);

  const handleMouseDown = useCallback((e: React.MouseEvent) => {
    e.preventDefault();
    setIsDragging(true);
    setDragStart({ x: e.clientX, y: e.clientY });
    setCropStart({ x: cropRegion.x, y: cropRegion.y });
  }, [cropRegion.x, cropRegion.y]);

  const handleMouseMove = useCallback((e: React.MouseEvent) => {
    if (!isDragging || !imageRef.current) return;

    const imgWidth = imageRef.current.offsetWidth;
    const imgHeight = imageRef.current.offsetHeight;

    // Calculate delta as percentage of displayed image
    const deltaX = ((e.clientX - dragStart.x) / imgWidth) * 100;
    const deltaY = ((e.clientY - dragStart.y) / imgHeight) * 100;

    setCropRegion(prev => {
      // Add delta to move crop in same direction as mouse
      let newX = cropStart.x + deltaX;
      let newY = cropStart.y + deltaY;

      // Clamp to bounds
      newX = Math.max(0, Math.min(100 - prev.width, newX));
      newY = Math.max(0, Math.min(100 - prev.height, newY));

      return { ...prev, x: newX, y: newY };
    });
  }, [isDragging, dragStart, cropStart]);

  const handleMouseUp = useCallback(() => {
    setIsDragging(false);
  }, []);

  const handleZoom = useCallback((zoomIn: boolean) => {
    setCropRegion(prev => {
      const zoomFactor = zoomIn ? 0.9 : 1.1;
      const aspectRatio = ImageService.ASPECT_RATIO;

      // Calculate new dimensions while maintaining 16:9 aspect ratio
      const widthInPixels = (prev.width / 100) * imageSize.width;
      const newWidthInPixels = widthInPixels * zoomFactor;
      const newHeightInPixels = newWidthInPixels / aspectRatio;

      let newWidth = (newWidthInPixels / imageSize.width) * 100;
      let newHeight = (newHeightInPixels / imageSize.height) * 100;

      // Clamp to valid range
      if (newWidth > 100) {
        newWidth = 100;
        const w = (newWidth / 100) * imageSize.width;
        newHeight = (w / aspectRatio / imageSize.height) * 100;
      }
      if (newHeight > 100) {
        newHeight = 100;
        const h = (newHeight / 100) * imageSize.height;
        newWidth = (h * aspectRatio / imageSize.width) * 100;
      }

      // Minimum crop size (20%)
      if (newWidth < 20 || newHeight < 20) {
        return prev;
      }

      // Center the crop around current center
      let newX = prev.x + (prev.width - newWidth) / 2;
      let newY = prev.y + (prev.height - newHeight) / 2;

      // Clamp position
      newX = Math.max(0, Math.min(100 - newWidth, newX));
      newY = Math.max(0, Math.min(100 - newHeight, newY));

      return { x: newX, y: newY, width: newWidth, height: newHeight };
    });
  }, [imageSize]);

  const handleCrop = async () => {
    setProcessing(true);
    try {
      const croppedFile = await ImageService.cropForFrameTV(file, cropRegion);
      onCropComplete(croppedFile);
    } catch (error) {
      console.error('Crop failed:', error);
      alert('Failed to crop image. Please try again.');
    } finally {
      setProcessing(false);
    }
  };

  // Calculate crop overlay position in pixels relative to the displayed image
  const overlayStyle = {
    left: `${(cropRegion.x / 100) * displayedImageSize.width}px`,
    top: `${(cropRegion.y / 100) * displayedImageSize.height}px`,
    width: `${(cropRegion.width / 100) * displayedImageSize.width}px`,
    height: `${(cropRegion.height / 100) * displayedImageSize.height}px`,
  };

  return (
    <div style={{
      position: 'fixed',
      top: 0,
      left: 0,
      right: 0,
      bottom: 0,
      backgroundColor: 'rgba(0, 0, 0, 0.95)',
      zIndex: 1000,
      display: 'flex',
      flexDirection: 'column',
      alignItems: 'center',
      justifyContent: 'center',
      padding: '20px',
    }}>
      <div style={{
        backgroundColor: '#1a1a1a',
        borderRadius: '12px',
        padding: '20px',
        maxWidth: '1000px',
        width: '100%',
        maxHeight: '95vh',
        overflow: 'auto',
      }}>
        <h2 style={{ color: 'white', margin: '0 0 8px 0', textAlign: 'center' }}>
          Crop for Frame TV
        </h2>
        <p style={{ color: '#aaa', textAlign: 'center', margin: '0 0 15px 0', fontSize: '14px' }}>
          Drag to position. Use +/- to zoom. Green area will be cropped to 3840x2160.
        </p>

        {/* Main cropping area */}
        <div
          ref={containerRef}
          style={{
            position: 'relative',
            display: 'inline-block',
            width: '100%',
            cursor: isDragging ? 'grabbing' : 'grab',
            borderRadius: '8px',
            overflow: 'hidden',
            backgroundColor: '#000',
            userSelect: 'none',
          }}
          onMouseDown={handleMouseDown}
          onMouseMove={handleMouseMove}
          onMouseUp={handleMouseUp}
          onMouseLeave={handleMouseUp}
        >
          {imageUrl && (
            <div style={{ position: 'relative', display: 'inline-block', width: '100%' }}>
              {/* Full image (dimmed) */}
              <img
                ref={imageRef}
                src={imageUrl}
                alt="Original"
                style={{
                  width: '100%',
                  height: 'auto',
                  display: 'block',
                }}
                draggable={false}
                onLoad={() => {
                  if (imageRef.current) {
                    setDisplayedImageSize({
                      width: imageRef.current.offsetWidth,
                      height: imageRef.current.offsetHeight,
                    });
                  }
                }}
              />

              {/* Dark overlay over entire image */}
              <div style={{
                position: 'absolute',
                top: 0,
                left: 0,
                right: 0,
                bottom: 0,
                backgroundColor: 'rgba(0, 0, 0, 0.6)',
                pointerEvents: 'none',
              }} />

              {/* Crop window - shows the actual selected area clearly */}
              {displayedImageSize.width > 0 && (
                <div
                  style={{
                    position: 'absolute',
                    ...overlayStyle,
                    border: '3px solid #4CAF50',
                    boxSizing: 'border-box',
                    pointerEvents: 'none',
                    overflow: 'hidden',
                  }}
                >
                  {/* Show the cropped portion of the image at full brightness */}
                  <img
                    src={imageUrl}
                    alt="Crop preview"
                    style={{
                      position: 'absolute',
                      width: `${displayedImageSize.width}px`,
                      height: `${displayedImageSize.height}px`,
                      left: `-${(cropRegion.x / 100) * displayedImageSize.width}px`,
                      top: `-${(cropRegion.y / 100) * displayedImageSize.height}px`,
                      maxWidth: 'none',
                    }}
                    draggable={false}
                  />

                  {/* Corner markers */}
                  {['top-left', 'top-right', 'bottom-left', 'bottom-right'].map((corner) => (
                    <div
                      key={corner}
                      style={{
                        position: 'absolute',
                        width: '16px',
                        height: '16px',
                        backgroundColor: '#4CAF50',
                        borderRadius: '2px',
                        ...(corner.includes('top') ? { top: '-2px' } : { bottom: '-2px' }),
                        ...(corner.includes('left') ? { left: '-2px' } : { right: '-2px' }),
                      }}
                    />
                  ))}

                  {/* Aspect ratio label */}
                  <div style={{
                    position: 'absolute',
                    top: '50%',
                    left: '50%',
                    transform: 'translate(-50%, -50%)',
                    color: 'white',
                    backgroundColor: 'rgba(0, 0, 0, 0.8)',
                    padding: '6px 12px',
                    borderRadius: '4px',
                    fontSize: '14px',
                    fontWeight: 'bold',
                    whiteSpace: 'nowrap',
                  }}>
                    16:9 (3840x2160)
                  </div>
                </div>
              )}
            </div>
          )}
        </div>

        {/* Zoom controls */}
        <div style={{
          display: 'flex',
          justifyContent: 'center',
          alignItems: 'center',
          gap: '15px',
          marginTop: '15px',
        }}>
          <button
            onClick={() => handleZoom(false)}
            style={{
              padding: '10px 24px',
              fontSize: '20px',
              border: 'none',
              borderRadius: '6px',
              backgroundColor: '#444',
              color: 'white',
              cursor: 'pointer',
            }}
            title="Zoom out (show more of image)"
          >
            -
          </button>
          <span style={{ color: '#888', fontSize: '14px' }}>Zoom</span>
          <button
            onClick={() => handleZoom(true)}
            style={{
              padding: '10px 24px',
              fontSize: '20px',
              border: 'none',
              borderRadius: '6px',
              backgroundColor: '#444',
              color: 'white',
              cursor: 'pointer',
            }}
            title="Zoom in (crop tighter)"
          >
            +
          </button>
        </div>

        {/* Action buttons */}
        <div style={{
          display: 'flex',
          justifyContent: 'center',
          gap: '15px',
          marginTop: '20px',
        }}>
          <button
            onClick={onCancel}
            disabled={processing}
            style={{
              padding: '12px 30px',
              fontSize: '16px',
              border: 'none',
              borderRadius: '6px',
              backgroundColor: '#555',
              color: 'white',
              cursor: processing ? 'not-allowed' : 'pointer',
              opacity: processing ? 0.5 : 1,
            }}
          >
            Cancel
          </button>
          <button
            onClick={handleCrop}
            disabled={processing}
            style={{
              padding: '12px 30px',
              fontSize: '16px',
              border: 'none',
              borderRadius: '6px',
              backgroundColor: '#4CAF50',
              color: 'white',
              cursor: processing ? 'not-allowed' : 'pointer',
              opacity: processing ? 0.5 : 1,
            }}
          >
            {processing ? 'Processing...' : 'Crop & Upload'}
          </button>
        </div>

        <p style={{
          color: '#666',
          textAlign: 'center',
          fontSize: '12px',
          marginTop: '12px',
          marginBottom: 0,
        }}>
          Exports as PNG with metadata stripped for mat-free display
        </p>
      </div>
    </div>
  );
};
