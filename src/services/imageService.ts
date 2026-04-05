export class ImageService {
  // Frame TV 4K dimensions - exact size required for no-mat display
  static readonly FRAME_TV_WIDTH = 3840;
  static readonly FRAME_TV_HEIGHT = 2160;
  static readonly ASPECT_RATIO = 16 / 9;

  static async convertToBase64(file: File): Promise<string> {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(reader.result as string);
      reader.onerror = reject;
      reader.readAsDataURL(file);
    });
  }

  /**
   * Load an image from a File object
   */
  static async loadImage(file: File): Promise<HTMLImageElement> {
    return new Promise((resolve, reject) => {
      const img = new Image();
      img.onload = () => {
        URL.revokeObjectURL(img.src);
        resolve(img);
      };
      img.onerror = reject;
      img.src = URL.createObjectURL(file);
    });
  }

  /**
   * Crop image to exact Frame TV dimensions (3840x2160) and strip all metadata.
   * The crop region is specified as percentages of the original image.
   */
  static async cropForFrameTV(
    file: File,
    cropRegion: { x: number; y: number; width: number; height: number }
  ): Promise<File> {
    const img = await this.loadImage(file);

    const canvas = document.createElement('canvas');
    canvas.width = this.FRAME_TV_WIDTH;
    canvas.height = this.FRAME_TV_HEIGHT;

    const ctx = canvas.getContext('2d');
    if (!ctx) {
      throw new Error('Could not get canvas context');
    }

    // Calculate source coordinates from percentages
    const sourceX = (cropRegion.x / 100) * img.width;
    const sourceY = (cropRegion.y / 100) * img.height;
    const sourceWidth = (cropRegion.width / 100) * img.width;
    const sourceHeight = (cropRegion.height / 100) * img.height;

    // Draw the cropped region scaled to Frame TV dimensions
    // Using canvas automatically strips EXIF data
    ctx.drawImage(
      img,
      sourceX,
      sourceY,
      sourceWidth,
      sourceHeight,
      0,
      0,
      this.FRAME_TV_WIDTH,
      this.FRAME_TV_HEIGHT
    );

    // Convert to PNG blob (PNG preserves quality and canvas strips metadata)
    return new Promise((resolve, reject) => {
      canvas.toBlob(
        (blob) => {
          if (blob) {
            // Create new file with .png extension
            const baseName = file.name.replace(/\.[^/.]+$/, '');
            const newFile = new File([blob], `${baseName}_frametv.png`, {
              type: 'image/png',
              lastModified: Date.now(),
            });
            resolve(newFile);
          } else {
            reject(new Error('Failed to create image blob'));
          }
        },
        'image/png',
        1.0
      );
    });
  }

  /**
   * Calculate the default crop region to fill 16:9 aspect ratio
   * Returns crop region as percentages
   */
  static calculateDefaultCrop(
    imageWidth: number,
    imageHeight: number
  ): { x: number; y: number; width: number; height: number } {
    const imageAspect = imageWidth / imageHeight;

    if (imageAspect > this.ASPECT_RATIO) {
      // Image is wider than 16:9 - crop sides
      const targetWidth = imageHeight * this.ASPECT_RATIO;
      const widthPercent = (targetWidth / imageWidth) * 100;
      const xPercent = (100 - widthPercent) / 2;
      return { x: xPercent, y: 0, width: widthPercent, height: 100 };
    } else {
      // Image is taller than 16:9 - crop top/bottom
      const targetHeight = imageWidth / this.ASPECT_RATIO;
      const heightPercent = (targetHeight / imageHeight) * 100;
      const yPercent = (100 - heightPercent) / 2;
      return { x: 0, y: yPercent, width: 100, height: heightPercent };
    }
  }

  static async resizeImage(file: File, maxWidth: number, maxHeight: number): Promise<File> {
    return new Promise((resolve) => {
      const canvas = document.createElement('canvas');
      const ctx = canvas.getContext('2d');
      const img = new Image();

      img.onload = () => {
        const aspectRatio = img.width / img.height;
        let { width, height } = img;

        if (width > maxWidth) {
          width = maxWidth;
          height = width / aspectRatio;
        }

        if (height > maxHeight) {
          height = maxHeight;
          width = height * aspectRatio;
        }

        canvas.width = width;
        canvas.height = height;

        ctx?.drawImage(img, 0, 0, width, height);

        canvas.toBlob((blob) => {
          if (blob) {
            const resizedFile = new File([blob], file.name, {
              type: file.type,
              lastModified: Date.now(),
            });
            resolve(resizedFile);
          } else {
            resolve(file);
          }
        }, file.type);
      };

      img.src = URL.createObjectURL(file);
    });
  }

  static validateImageFile(file: File): boolean {
    const validTypes = ['image/jpeg', 'image/jpg', 'image/png', 'image/gif'];
    const maxSize = 50 * 1024 * 1024; // 50MB to allow high-res source images

    return validTypes.includes(file.type) && file.size <= maxSize;
  }

  static getFrameTVAspectRatio(): number {
    return this.ASPECT_RATIO;
  }

  static getFrameTVDimensions(): { width: number; height: number } {
    return { width: this.FRAME_TV_WIDTH, height: this.FRAME_TV_HEIGHT };
  }
}
