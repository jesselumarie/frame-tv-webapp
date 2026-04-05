import { TVStatus, TVResponse, ArtImage } from '../types/tv';

export class FrameTVService {
  private baseUrl = 'http://localhost:8000';

  async connect(): Promise<boolean> {
    try {
      const response = await fetch(`${this.baseUrl}/tv/connect`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
      });

      const data = await response.json();
      return data.success;
    } catch (error) {
      console.error('Failed to connect to Frame TV:', error);
      return false;
    }
  }

  async getStatus(): Promise<TVStatus> {
    try {
      const response = await fetch(`${this.baseUrl}/tv/status`);
      const data = await response.json();
      
      return {
        connected: data.connected,
        artMode: data.art_mode,
        currentImage: data.current_image
      };
    } catch (error) {
      console.error('Failed to get TV status:', error);
      return {
        connected: false,
        artMode: false
      };
    }
  }

  async toggleArtMode(): Promise<TVResponse> {
    try {
      const response = await fetch(`${this.baseUrl}/tv/art-mode/toggle`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
      });

      const data = await response.json();
      return {
        success: data.success,
        message: data.message
      };
    } catch (error) {
      console.error('Failed to toggle art mode:', error);
      return { success: false, message: 'Failed to toggle art mode' };
    }
  }

  async getArtImages(): Promise<ArtImage[]> {
    try {
      const response = await fetch(`${this.baseUrl}/art/images`);
      const images = await response.json();

      // Deduplicate images by ID (backend sometimes returns duplicates)
      const seen = new Set<string>();
      const uniqueImages: ArtImage[] = [];

      for (const img of images) {
        if (!seen.has(img.id)) {
          seen.add(img.id);
          uniqueImages.push({
            id: img.id,
            name: img.name,
            url: img.url,
            thumbnail: img.thumbnail,
            selected: img.selected,
            is_built_in: img.is_built_in
          });
        }
      }

      return uniqueImages;
    } catch (error) {
      console.error('Failed to get art images:', error);
      return [];
    }
  }

  async uploadImage(file: File): Promise<TVResponse> {
    try {
      const formData = new FormData();
      formData.append('file', file);

      const response = await fetch(`${this.baseUrl}/art/upload`, {
        method: 'POST',
        body: formData,
      });

      const data = await response.json();
      return {
        success: data.success,
        message: data.message
      };
    } catch (error) {
      console.error('Failed to upload image:', error);
      return { success: false, message: 'Failed to upload image' };
    }
  }

  async deleteImage(imageId: string): Promise<TVResponse> {
    try {
      const response = await fetch(`${this.baseUrl}/art/delete/${imageId}`, {
        method: 'DELETE',
      });

      const data = await response.json();
      return {
        success: data.success,
        message: data.message
      };
    } catch (error) {
      console.error('Failed to delete image:', error);
      return { success: false, message: 'Failed to delete image' };
    }
  }

  async selectImage(imageId: string): Promise<TVResponse> {
    try {
      const response = await fetch(`${this.baseUrl}/art/select/${imageId}`, {
        method: 'POST',
      });

      const data = await response.json();
      return {
        success: data.success,
        message: data.message
      };
    } catch (error) {
      console.error('Failed to select image:', error);
      return { success: false, message: 'Failed to select image' };
    }
  }

  async setSlideshow(enabled: boolean, duration: number, shuffle: boolean): Promise<TVResponse> {
    try {
      const response = await fetch(`${this.baseUrl}/art/slideshow?enabled=${enabled}&duration=${duration}&shuffle=${shuffle}`, {
        method: 'POST',
      });

      const data = await response.json();
      return {
        success: data.success,
        message: data.message
      };
    } catch (error) {
      console.error('Failed to set slideshow:', error);
      return { success: false, message: 'Failed to set slideshow' };
    }
  }

  async changeMatte(imageId: string, matte: string = 'none'): Promise<TVResponse> {
    try {
      const response = await fetch(`${this.baseUrl}/art/matte/${imageId}?matte=${matte}`, {
        method: 'POST',
      });

      const data = await response.json();
      return {
        success: data.success,
        message: data.message
      };
    } catch (error) {
      console.error('Failed to change matte:', error);
      return { success: false, message: 'Failed to change matte' };
    }
  }

  disconnect(): void {
    fetch(`${this.baseUrl}/tv/disconnect`, {
      method: 'POST',
    }).catch(error => {
      console.error('Failed to disconnect:', error);
    });
  }

  async getThumbnail(imageId: string): Promise<string> {
    // Return the backend proxy URL - the backend will fetch the actual image from the TV
    // This avoids CORS issues with direct browser-to-TV requests
    return `${this.baseUrl}/art/thumbnail/${imageId}`;
  }

  clearStoredToken(): void {
    // No longer needed with HTTP API
  }
}