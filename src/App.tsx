import { useState, useEffect } from "react";
import { StatusDisplay } from "./components/StatusDisplay";
import { TVController } from "./components/TVController";
import { ImageUpload } from "./components/ImageUpload";
import { ImageGallery } from "./components/ImageGallery";
import { ImagePreview } from "./components/ImagePreview";
import { Settings } from "./components/Settings";
import { DebugLogs } from "./components/DebugLogs";
import { FrameTVService } from "./services/frameTV";
import { TVStatus, ArtImage } from "./types/tv";

const frameTV = new FrameTVService();

function App() {
  const [tvStatus, setTvStatus] = useState<TVStatus>({
    connected: false,
    artMode: false,
  });
  const [connecting, setConnecting] = useState(false);
  const [images, setImages] = useState<ArtImage[]>([]);
  const [previewImage, setPreviewImage] = useState<ArtImage | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    // Initial status check
    updateStatus();

    // Poll status every 5 seconds
    const interval = setInterval(updateStatus, 5000);
    return () => clearInterval(interval);
  }, []);

  const updateStatus = async () => {
    try {
      const status = await frameTV.getStatus();
      setTvStatus(status);

      if (status.connected) {
        const artImages = await frameTV.getArtImages();
        setImages(artImages);
      }
    } catch (err) {
      console.error("Failed to update status:", err);
    }
  };

  const handleConnect = async () => {
    // If already connected, just refresh status instead of reconnecting
    if (tvStatus.connected) {
      console.log("Already connected, refreshing status...");
      await updateStatus();
      return;
    }

    setConnecting(true);
    setError(null);

    try {
      const connected = await frameTV.connect();
      if (connected) {
        await updateStatus();
        setError(null);
      } else {
        setError(
          "Failed to connect to Frame TV. Make sure:\n• Your TV is on the same network (192.168.1.35)\n• The TV is powered on\n• You allow the connection on your TV when prompted\n• Your device and API keys are correct"
        );
      }
    } catch (err) {
      setError("Connection error: " + (err as Error).message);
    } finally {
      setConnecting(false);
    }
  };

  const handleDisconnect = () => {
    frameTV.disconnect();
    setTvStatus({ connected: false, artMode: false });
    setImages([]);
    setPreviewImage(null);
  };

  const handleToggleArtMode = async () => {
    try {
      const result = await frameTV.toggleArtMode();
      if (result.success) {
        setTvStatus((prev) => ({ ...prev, artMode: !prev.artMode }));
        setError(null);
      } else {
        setError("Failed to toggle art mode: " + result.message);
      }
    } catch (err) {
      setError("Art mode toggle error: " + (err as Error).message);
    }
  };

  const handleImageUpload = async (file: File) => {
    if (!tvStatus.connected) {
      setError("Please connect to TV first");
      return;
    }

    try {
      // File is already cropped to 3840x2160 PNG with metadata stripped by ImageCropper
      const result = await frameTV.uploadImage(file);

      if (result.success) {
        // Refresh the image list from TV after successful upload
        await updateStatus();
        setError(null);
      } else {
        setError("Upload failed: " + result.message);
      }
    } catch (err) {
      setError("Upload error: " + (err as Error).message);
    }
  };

  const handleImageSelect = async (imageId: string) => {
    try {
      const result = await frameTV.selectImage(imageId);

      if (result.success) {
        setImages((prev) =>
          prev.map((img) => ({
            ...img,
            selected: img.id === imageId,
          }))
        );

        const selectedImage = images.find((img) => img.id === imageId);
        if (selectedImage) {
          setTvStatus((prev) => ({
            ...prev,
            currentImage: selectedImage.name,
          }));
        }
        setError(null);
      } else {
        setError("Failed to select image: " + result.message);
      }
    } catch (err) {
      setError("Selection error: " + (err as Error).message);
    }
  };

  const handleImageDelete = async (imageId: string) => {
    try {
      const result = await frameTV.deleteImage(imageId);

      if (result.success) {
        setImages((prev) => prev.filter((img) => img.id !== imageId));
        if (previewImage?.id === imageId) {
          setPreviewImage(null);
        }
        setError(null);
      } else {
        setImages((prev) => prev.filter((img) => img.id !== imageId));
        if (previewImage?.id === imageId) {
          setPreviewImage(null);
        }
        setError(null);
      }
    } catch (err) {
      setError("Delete error: " + (err as Error).message);
    }
  };

  const handleImagePreview = (image: ArtImage) => {
    setPreviewImage(image);
  };

  return (
    <div
      style={{
        maxWidth: "1200px",
        margin: "0 auto",
        padding: "20px",
        fontFamily: "system-ui, -apple-system, sans-serif",
      }}
    >
      <StatusDisplay status={tvStatus} connecting={connecting} />

      <Settings
        onSettingsChange={() => {
          frameTV.disconnect();
          setTvStatus({ connected: false, artMode: false });
          setError(null);
        }}
      />

      {error && (
        <div
          style={{
            padding: "15px",
            backgroundColor: "#ffebee",
            border: "1px solid #f44336",
            borderRadius: "4px",
            color: "#c62828",
            marginBottom: "20px",
            whiteSpace: "pre-line",
          }}
        >
          ⚠️ {error}
        </div>
      )}

      <TVController
        connected={tvStatus.connected}
        artMode={tvStatus.artMode}
        onConnect={handleConnect}
        onDisconnect={handleDisconnect}
        onToggleArtMode={handleToggleArtMode}
      />

      <div style={{ marginTop: "20px" }}>
        <ImageUpload
          onImageUpload={handleImageUpload}
          disabled={!tvStatus.connected}
        />
      </div>

      {previewImage && (
        <ImagePreview
          imageUrl={`http://localhost:8000/art/thumbnail/${previewImage.id}`}
          imageName={previewImage.name}
        />
      )}

      <div style={{ marginTop: "20px" }}>
        <ImageGallery
          images={images}
          onImageSelect={handleImageSelect}
          onImageDelete={handleImageDelete}
          onImagePreview={handleImagePreview}
        />
      </div>

      {/* Debug Logs Component */}
      <DebugLogs />
    </div>
  );
}

export default App;
