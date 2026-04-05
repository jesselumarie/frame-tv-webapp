import React, { useState, useRef } from 'react';
import { ImageService } from '../services/imageService';
import { ImageCropper } from './ImageCropper';

interface ImageUploadProps {
  onImageUpload: (file: File) => void;
  disabled?: boolean;
}

export const ImageUpload: React.FC<ImageUploadProps> = ({ onImageUpload, disabled = false }) => {
  const [dragOver, setDragOver] = useState(false);
  const [fileToCrop, setFileToCrop] = useState<File | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(true);
  };

  const handleDragLeave = (e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(false);
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(false);

    const files = Array.from(e.dataTransfer.files);
    handleFiles(files);
  };

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = Array.from(e.target.files || []);
    handleFiles(files);
    // Reset input so same file can be selected again
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  const handleFiles = (files: File[]) => {
    // Process one file at a time with cropper
    const file = files[0];
    if (file) {
      if (ImageService.validateImageFile(file)) {
        setFileToCrop(file);
      } else {
        alert(`Invalid file: ${file.name}. Please use JPEG, PNG, or GIF files under 50MB.`);
      }
    }
  };

  const handleCropComplete = (croppedFile: File) => {
    setFileToCrop(null);
    onImageUpload(croppedFile);
  };

  const handleCropCancel = () => {
    setFileToCrop(null);
  };

  const handleClick = () => {
    if (!disabled && fileInputRef.current) {
      fileInputRef.current.click();
    }
  };

  return (
    <>
      <div style={{
        padding: '20px',
        backgroundColor: '#ffffff',
        borderRadius: '8px',
        border: '1px solid #ddd',
        marginBottom: '20px'
      }}>
        <h3>Upload Images</h3>
        <p style={{ fontSize: '13px', color: '#666', margin: '0 0 15px 0' }}>
          Images are cropped to 3840x2160 (16:9) and stripped of metadata for no-mat display
        </p>

        <div
          onDragOver={handleDragOver}
          onDragLeave={handleDragLeave}
          onDrop={handleDrop}
          onClick={handleClick}
          style={{
            border: `2px dashed ${dragOver ? '#4CAF50' : '#ccc'}`,
            borderRadius: '8px',
            padding: '40px',
            textAlign: 'center',
            cursor: disabled ? 'not-allowed' : 'pointer',
            backgroundColor: dragOver ? '#f0fff0' : '#f9f9f9',
            opacity: disabled ? 0.5 : 1
          }}
        >
          <div style={{ fontSize: '48px', marginBottom: '10px' }}>
            {dragOver ? '+' : ''}
          </div>
          <p style={{ margin: '0', fontSize: '16px', color: '#666' }}>
            {disabled
              ? 'Connect to TV first'
              : dragOver
                ? 'Drop image here'
                : 'Click or drag image here to upload'
            }
          </p>
          <p style={{ margin: '10px 0 0 0', fontSize: '12px', color: '#999' }}>
            Supports JPEG, PNG, GIF (high-res recommended)
          </p>
        </div>

        <input
          ref={fileInputRef}
          type="file"
          accept="image/*"
          onChange={handleFileSelect}
          style={{ display: 'none' }}
          disabled={disabled}
        />
      </div>

      {/* Cropper modal */}
      {fileToCrop && (
        <ImageCropper
          file={fileToCrop}
          onCropComplete={handleCropComplete}
          onCancel={handleCropCancel}
        />
      )}
    </>
  );
};
