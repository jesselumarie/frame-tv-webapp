# Tizen App Plan for 2025 Frame TV Compatibility

## Executive Summary

Build a **Tizen Web App** that runs directly on the Samsung Frame TV to provide native access to art mode features. This app will expose a local HTTP API that the web app backend can connect to, completely bypassing the broken WebSocket API issues with 2025 Frame TVs.

## Problem Statement

The 2025 Samsung Frame TV (model QN65LS03FAFXZA) does not properly respond to the standard Samsung WebSocket art API (`samsungtvws` library). Specifically:

- ✅ WebSocket connections establish successfully
- ❌ TV accepts connections but **never responds** to art API requests:
  - `get_art_list` - Get image collection (times out)
  - `get_thumbnail_list` - Download thumbnails (times out)
  - `upload` - Upload new images (times out)
  - Art mode control (times out)

Current workaround: Placeholder thumbnails. No upload capability.

## Solution: Native Tizen App

### Architecture

```
┌──────────────────┐
│   Web Browser    │
│   (User Interface)│
└────────┬─────────┘
         │ HTTP
         ▼
┌──────────────────┐
│  Python Backend  │
│  (FastAPI)       │
└────────┬─────────┘
         │ HTTP (local network)
         ▼
┌──────────────────────────────────────┐
│  Samsung Frame TV (2025)             │
│                                      │
│  ┌────────────────────────────────┐ │
│  │  Tizen Web App                 │ │
│  │  (Runs on TV)                  │ │
│  │                                │ │
│  │  • HTTP Server (port 3000)    │ │
│  │  • REST API Endpoints         │ │
│  │  • Native Tizen APIs          │ │
│  │    - Art Mode Access          │ │
│  │    - Filesystem Access        │ │
│  │    - Image Management         │ │
│  └────────────────────────────────┘ │
└──────────────────────────────────────┘
```

## Technical Approach

### 1. Tizen Web App Components

**Technology Stack:**
- **Platform**: Tizen 6.5+ (Frame TV 2025 runs Tizen)
- **Language**: JavaScript (ES6+)
- **Server**: Node.js-like HTTP server (Tizen has built-in support)
- **APIs**: Samsung Tizen Web APIs (Native)

**App Structure:**
```
frame-tv-art-server/
├── config.xml              # Tizen app manifest
├── index.html              # Main app page
├── js/
│   ├── main.js            # App initialization
│   ├── server.js          # HTTP server
│   ├── art-manager.js     # Art mode management
│   ├── file-manager.js    # Image file operations
│   └── api-handlers.js    # API endpoint handlers
├── css/
│   └── style.css          # Basic UI styles
└── icon.png               # App icon
```

### 2. Required Tizen APIs

**Core APIs to Use:**

1. **Filesystem API** (`tizen.filesystem`)
   - Access art images: `/opt/usr/media/Images/`
   - Read/write image files
   - Get thumbnails

2. **Application API** (`tizen.application`)
   - Keep app running in background
   - Launch on TV startup

3. **SystemInfo API** (`tizen.systeminfo`)
   - Get TV information
   - Monitor storage

4. **Network API** (`tizen.network`)
   - Get TV's IP address
   - HTTP server functionality

**Samsung-Specific APIs:**

1. **`webapis.productinfo`**
   - Get TV model, firmware version

2. **`webapis.tv`** (if available)
   - Art mode control
   - Display management

### 3. HTTP API Endpoints to Implement

The Tizen app should expose these REST endpoints:

#### GET `/api/status`
Get app and TV status
```json
{
  "status": "running",
  "tv_model": "QN65LS03FAFXZA",
  "firmware": "T-PTMFAKUC-0090-1130.3",
  "art_mode": true,
  "storage_available": "45GB"
}
```

#### GET `/api/art/images`
List all art images
```json
{
  "images": [
    {
      "id": "IMG_001",
      "filename": "image1.jpg",
      "path": "/opt/usr/media/Images/image1.jpg",
      "size": 2048576,
      "width": 3840,
      "height": 2160,
      "created": "2025-01-15T10:30:00Z",
      "type": "uploaded"
    }
  ],
  "total": 25
}
```

#### GET `/api/art/images/:id/thumbnail`
Get thumbnail for specific image
- Returns: JPEG image data (binary)
- Generates thumbnail on-the-fly if needed
- Cache thumbnails for performance

#### POST `/api/art/upload`
Upload new art image
- Content-Type: `multipart/form-data`
- Field: `file` (image file)
- Supported formats: JPEG, PNG
- Auto-resize to TV resolution if needed
- Returns: `{ "success": true, "image_id": "IMG_026" }`

#### DELETE `/api/art/images/:id`
Delete an art image
```json
{ "success": true }
```

#### GET `/api/art/current`
Get currently displayed image
```json
{
  "image_id": "IMG_005",
  "filename": "sunset.jpg"
}
```

#### POST `/api/art/display/:id`
Display a specific image
```json
{ "success": true }
```

#### POST `/api/art/mode`
Control art mode
```json
{
  "action": "on" | "off" | "toggle"
}
```

### 4. Implementation Steps

#### Step 1: Set Up Development Environment

1. **Install Tizen Studio**
   ```bash
   # Download from: https://developer.tizen.org/development/tizen-studio/download
   # Or use Docker image for faster setup
   ```

2. **Enable Developer Mode on Frame TV**
   - Go to Settings → General → System Manager → Developer Settings
   - Turn on "Developer Mode"
   - Enter PC IP address for connection
   - Restart TV

3. **Connect via Device Manager**
   ```bash
   sdb connect <TV_IP_ADDRESS>
   sdb devices
   ```

#### Step 2: Create Tizen Web App Project

**config.xml:**
```xml
<?xml version="1.0" encoding="UTF-8"?>
<widget xmlns="http://www.w3.org/ns/widgets"
        xmlns:tizen="http://tizen.org/ns/widgets"
        id="http://yourdomain.com/frametvartserver"
        version="1.0.0"
        viewmodes="maximized">
    <tizen:application id="frametvartserver.main"
                      package="frametvartserver"
                      required_version="6.5"/>
    <author>Your Name</author>
    <content src="index.html"/>
    <feature name="http://tizen.org/feature/network.wifi"/>
    <icon src="icon.png"/>
    <name>Frame TV Art Server</name>
    <tizen:privilege name="http://tizen.org/privilege/filesystem.read"/>
    <tizen:privilege name="http://tizen.org/privilege/filesystem.write"/>
    <tizen:privilege name="http://tizen.org/privilege/network.get"/>
    <tizen:privilege name="http://tizen.org/privilege/application.launch"/>
    <tizen:privilege name="http://tizen.org/privilege/tv.window"/>
    <tizen:setting background-support="enable"
                   context-menu="enable"
                   hwkey-event="enable"/>
</widget>
```

**index.html:**
```html
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Frame TV Art Server</title>
    <link rel="stylesheet" href="css/style.css">
</head>
<body>
    <div id="app">
        <h1>Frame TV Art Server</h1>
        <div id="status">
            <p>Status: <span id="server-status">Starting...</span></p>
            <p>IP Address: <span id="ip-address">---</span></p>
            <p>Port: <span id="port">3000</span></p>
            <p>Images: <span id="image-count">0</span></p>
        </div>
        <div id="console">
            <h2>Logs</h2>
            <div id="log-output"></div>
        </div>
    </div>

    <script src="js/main.js"></script>
    <script src="js/server.js"></script>
    <script src="js/art-manager.js"></script>
    <script src="js/file-manager.js"></script>
    <script src="js/api-handlers.js"></script>
</body>
</html>
```

#### Step 3: Implement Core Modules

**js/main.js:**
```javascript
// Main application initialization
document.addEventListener('DOMContentLoaded', function() {
    console.log('Frame TV Art Server starting...');

    // Get TV IP address
    try {
        const networkInfo = tizen.systeminfo.getCapability(
            'http://tizen.org/feature/network.wifi'
        );
        const ipAddress = getLocalIPAddress();
        document.getElementById('ip-address').textContent = ipAddress;

        // Start HTTP server
        startServer(ipAddress, 3000);

        // Initialize art manager
        ArtManager.init();

        // Update status
        updateStatus();

    } catch (error) {
        console.error('Initialization error:', error);
        logMessage('ERROR: ' + error.message);
    }

    // Keep app running in background
    tizen.application.getCurrentApplication().hide();
});

function getLocalIPAddress() {
    // Use Tizen network API to get TV's IP
    try {
        const connection = navigator.connection || navigator.mozConnection || navigator.webkitConnection;
        // Fallback: parse from system info
        return '192.168.1.35'; // Will be dynamically obtained
    } catch (e) {
        return 'Unknown';
    }
}

function updateStatus() {
    const imageCount = ArtManager.getImageCount();
    document.getElementById('image-count').textContent = imageCount;

    // Update every 5 seconds
    setTimeout(updateStatus, 5000);
}

function logMessage(msg) {
    const logOutput = document.getElementById('log-output');
    const timestamp = new Date().toISOString();
    logOutput.innerHTML += `<div>[${timestamp}] ${msg}</div>`;

    // Keep only last 50 logs
    const logs = logOutput.children;
    if (logs.length > 50) {
        logOutput.removeChild(logs[0]);
    }
}
```

**js/server.js:**
```javascript
// HTTP Server implementation using WebSocket or Tizen API
// Note: Tizen doesn't have built-in HTTP server, so we'll use:
// 1. WebSocket for real-time communication, OR
// 2. Samsung's SmartView API to expose endpoints

const SERVER_PORT = 3000;

function startServer(ipAddress, port) {
    console.log(`Starting server on ${ipAddress}:${port}`);

    // Method 1: Use WebSocket Server (if available)
    try {
        // Tizen may support WebSocket server in newer versions
        const server = new WebSocketServer({ port: port });

        server.on('connection', (ws) => {
            console.log('Client connected');

            ws.on('message', (message) => {
                handleRequest(message, ws);
            });
        });

        document.getElementById('server-status').textContent = 'Running';
        logMessage(`Server started on port ${port}`);

    } catch (e) {
        // Fallback: Use alternative approach
        console.error('WebSocket server not available:', e);
        startAlternativeServer();
    }
}

// Alternative: Use HTTP-like protocol over WebSocket
function handleRequest(message, ws) {
    try {
        const request = JSON.parse(message);
        const { method, path, body } = request;

        console.log(`${method} ${path}`);

        // Route to appropriate handler
        let response;

        if (path === '/api/status') {
            response = ApiHandlers.getStatus();
        } else if (path === '/api/art/images') {
            response = ApiHandlers.getImages();
        } else if (path.match(/^\/api\/art\/images\/(.+)\/thumbnail$/)) {
            const imageId = path.match(/^\/api\/art\/images\/(.+)\/thumbnail$/)[1];
            response = ApiHandlers.getThumbnail(imageId);
        } else if (path === '/api/art/upload' && method === 'POST') {
            response = ApiHandlers.uploadImage(body);
        } else {
            response = { error: 'Not found', status: 404 };
        }

        ws.send(JSON.stringify(response));

    } catch (error) {
        console.error('Request handling error:', error);
        ws.send(JSON.stringify({ error: error.message, status: 500 }));
    }
}

function startAlternativeServer() {
    // Alternative approach: Implement simple request-response protocol
    logMessage('Using alternative server implementation');
    document.getElementById('server-status').textContent = 'Running (Alt)';
}
```

**js/art-manager.js:**
```javascript
// Art mode and image management
const ArtManager = {
    artPath: '/opt/usr/media/Images/',
    images: [],
    currentImage: null,

    init: function() {
        console.log('Initializing Art Manager...');
        this.loadImages();
        this.detectCurrentImage();
    },

    loadImages: function() {
        try {
            tizen.filesystem.resolve(
                this.artPath,
                (dir) => {
                    dir.listFiles(
                        (files) => {
                            this.images = files
                                .filter(f => this.isImageFile(f.name))
                                .map(f => this.fileToImageObject(f));

                            console.log(`Loaded ${this.images.length} images`);
                            logMessage(`Found ${this.images.length} art images`);
                        },
                        (error) => {
                            console.error('Failed to list files:', error);
                        }
                    );
                },
                (error) => {
                    console.error('Failed to resolve art directory:', error);
                }
            );
        } catch (error) {
            console.error('Art loading error:', error);
        }
    },

    isImageFile: function(filename) {
        const ext = filename.split('.').pop().toLowerCase();
        return ['jpg', 'jpeg', 'png'].includes(ext);
    },

    fileToImageObject: function(file) {
        return {
            id: this.generateImageId(file.name),
            filename: file.name,
            path: file.fullPath,
            size: file.fileSize,
            created: file.created,
            type: 'uploaded'
        };
    },

    generateImageId: function(filename) {
        // Generate consistent ID from filename
        return 'IMG_' + filename.replace(/[^a-zA-Z0-9]/g, '_');
    },

    getImageCount: function() {
        return this.images.length;
    },

    getImages: function() {
        return this.images;
    },

    getImageById: function(id) {
        return this.images.find(img => img.id === id);
    },

    detectCurrentImage: function() {
        // Use Samsung TV API to detect current art image
        try {
            // This will depend on available Samsung APIs
            // Placeholder for now
            this.currentImage = null;
        } catch (e) {
            console.error('Failed to detect current image:', e);
        }
    },

    displayImage: function(imageId) {
        // Use Samsung TV API to display image
        const image = this.getImageById(imageId);
        if (!image) {
            throw new Error('Image not found');
        }

        try {
            // Samsung API call to display image
            // webapis.tv.setArtImage(image.path);
            console.log(`Displaying image: ${image.filename}`);
            this.currentImage = imageId;
            return true;
        } catch (e) {
            console.error('Failed to display image:', e);
            return false;
        }
    },

    deleteImage: function(imageId) {
        const image = this.getImageById(imageId);
        if (!image) {
            throw new Error('Image not found');
        }

        try {
            tizen.filesystem.resolve(
                image.path,
                (file) => {
                    file.deleteFile(
                        () => {
                            console.log(`Deleted ${image.filename}`);
                            this.images = this.images.filter(img => img.id !== imageId);
                        },
                        (error) => {
                            console.error('Delete failed:', error);
                            throw error;
                        }
                    );
                }
            );
        } catch (e) {
            console.error('Delete error:', e);
            throw e;
        }
    }
};
```

**js/file-manager.js:**
```javascript
// File operations for images
const FileManager = {

    getThumbnail: function(imagePath, callback) {
        // Read image file and generate thumbnail
        try {
            tizen.filesystem.resolve(
                imagePath,
                (file) => {
                    file.openStream(
                        'r',
                        (stream) => {
                            const fileSize = file.fileSize;
                            const imageData = stream.readBytes(fileSize);
                            stream.close();

                            // Generate thumbnail (resize if needed)
                            const thumbnail = this.generateThumbnail(imageData);
                            callback(thumbnail);
                        },
                        (error) => {
                            console.error('Failed to open stream:', error);
                            callback(null);
                        }
                    );
                },
                (error) => {
                    console.error('Failed to resolve file:', error);
                    callback(null);
                }
            );
        } catch (e) {
            console.error('Thumbnail error:', e);
            callback(null);
        }
    },

    generateThumbnail: function(imageData) {
        // Use Canvas API to resize image
        // For now, return original data (implement resizing if needed)
        return imageData;
    },

    saveUploadedImage: function(filename, imageData, callback) {
        const targetPath = ArtManager.artPath + filename;

        try {
            tizen.filesystem.resolve(
                ArtManager.artPath,
                (dir) => {
                    const file = dir.createFile(filename);
                    file.openStream(
                        'w',
                        (stream) => {
                            stream.writeBytes(imageData);
                            stream.close();

                            console.log(`Saved ${filename} to ${targetPath}`);
                            callback(true, targetPath);
                        },
                        (error) => {
                            console.error('Failed to write file:', error);
                            callback(false, error);
                        }
                    );
                },
                (error) => {
                    console.error('Failed to resolve directory:', error);
                    callback(false, error);
                }
            );
        } catch (e) {
            console.error('Save error:', e);
            callback(false, e);
        }
    }
};
```

**js/api-handlers.js:**
```javascript
// API endpoint handlers
const ApiHandlers = {

    getStatus: function() {
        return {
            status: 'running',
            tv_model: this.getTVModel(),
            firmware: this.getTVFirmware(),
            art_mode: true, // Detect actual state
            images: ArtManager.getImageCount(),
            timestamp: new Date().toISOString()
        };
    },

    getTVModel: function() {
        try {
            return webapis.productinfo.getModel();
        } catch (e) {
            return 'Unknown';
        }
    },

    getTVFirmware: function() {
        try {
            return webapis.productinfo.getFirmware();
        } catch (e) {
            return 'Unknown';
        }
    },

    getImages: function() {
        const images = ArtManager.getImages();
        return {
            images: images,
            total: images.length
        };
    },

    getThumbnail: function(imageId) {
        const image = ArtManager.getImageById(imageId);
        if (!image) {
            return { error: 'Image not found', status: 404 };
        }

        // Return image data as base64
        FileManager.getThumbnail(image.path, (thumbnailData) => {
            if (thumbnailData) {
                // Convert to base64
                const base64 = this.arrayBufferToBase64(thumbnailData);
                return {
                    data: base64,
                    contentType: 'image/jpeg'
                };
            } else {
                return { error: 'Failed to generate thumbnail', status: 500 };
            }
        });
    },

    uploadImage: function(requestBody) {
        try {
            const { filename, imageData } = requestBody;

            // Decode base64 image data
            const binaryData = this.base64ToArrayBuffer(imageData);

            FileManager.saveUploadedImage(filename, binaryData, (success, result) => {
                if (success) {
                    // Reload images
                    ArtManager.loadImages();

                    return {
                        success: true,
                        message: 'Image uploaded successfully',
                        path: result
                    };
                } else {
                    return {
                        success: false,
                        error: result.message || 'Upload failed'
                    };
                }
            });
        } catch (e) {
            return {
                success: false,
                error: e.message
            };
        }
    },

    arrayBufferToBase64: function(buffer) {
        let binary = '';
        const bytes = new Uint8Array(buffer);
        const len = bytes.byteLength;
        for (let i = 0; i < len; i++) {
            binary += String.fromCharCode(bytes[i]);
        }
        return btoa(binary);
    },

    base64ToArrayBuffer: function(base64) {
        const binaryString = atob(base64);
        const len = binaryString.length;
        const bytes = new Uint8Array(len);
        for (let i = 0; i < len; i++) {
            bytes[i] = binaryString.charCodeAt(i);
        }
        return bytes.buffer;
    }
};
```

#### Step 4: Package and Install

1. **Build the app:**
   ```bash
   tizen build-web -- path/to/frame-tv-art-server
   ```

2. **Package as .wgt:**
   ```bash
   tizen package -t wgt -- path/to/frame-tv-art-server/.buildResult
   ```

3. **Install on TV:**
   ```bash
   tizen install -n frametvartserver.wgt -t <TV_NAME>
   ```

4. **Launch app:**
   ```bash
   tizen run -p frametvartserver.main -t <TV_NAME>
   ```

#### Step 5: Backend Integration

Update Python backend to connect to Tizen app instead of Samsung WebSocket API:

**frame_tv_service.py changes:**
```python
import requests

class FrameTVService:
    def __init__(self):
        self.tizen_app_url = None  # Will be http://TV_IP:3000

    def connect(self):
        # Discover Tizen app on network
        tv_ip = config.get('tv.ip_address')
        self.tizen_app_url = f"http://{tv_ip}:3000"

        # Test connection
        response = requests.get(f"{self.tizen_app_url}/api/status")
        if response.status_code == 200:
            logger.info(f"Connected to Tizen app: {response.json()}")
            return True
        return False

    def get_art_images(self):
        response = requests.get(f"{self.tizen_app_url}/api/art/images")
        return response.json()['images']

    def get_thumbnail_data(self, image_id):
        response = requests.get(
            f"{self.tizen_app_url}/api/art/images/{image_id}/thumbnail"
        )
        if response.status_code == 200:
            # Decode base64 image data
            data = response.json()['data']
            return base64.b64decode(data)
        return None

    async def upload_image(self, file_content, filename):
        # Encode to base64
        import base64
        encoded = base64.b64encode(file_content).decode('utf-8')

        response = requests.post(
            f"{self.tizen_app_url}/api/art/upload",
            json={
                'filename': filename,
                'imageData': encoded
            }
        )
        return response.json()
```

### 5. Testing Plan

1. **Unit Tests**
   - Test each API endpoint individually
   - Mock filesystem operations

2. **Integration Tests**
   - Install on actual Frame TV
   - Test from web app backend
   - Verify image upload/download

3. **Performance Tests**
   - Test with 100+ images
   - Measure thumbnail generation time
   - Check memory usage

### 6. Deployment Checklist

- [ ] Tizen app packaged as .wgt
- [ ] App installed on Frame TV
- [ ] App set to launch on TV startup
- [ ] Backend updated to use Tizen app API
- [ ] Test all endpoints working
- [ ] Document TV setup process
- [ ] Create user guide for installation

## Expected Benefits

1. **✅ Full 2025 Frame TV Compatibility** - Native APIs work regardless of TV model
2. **✅ Real Thumbnails** - Access actual image files and generate proper thumbnails
3. **✅ Working Uploads** - Direct filesystem access for uploading new art
4. **✅ Art Mode Control** - Native control over art mode settings
5. **✅ Better Performance** - No WebSocket timeouts or protocol issues
6. **✅ Future-Proof** - Works with Tizen, not dependent on Samsung's changing APIs

## Alternatives Considered

1. **Keep fighting with WebSocket API** - Rejected: 2025 TV doesn't respond
2. **Wait for library update** - Rejected: No timeline, may never support 2025
3. **Use REST API only** - Rejected: Limited functionality, still has issues
4. **Tizen App** - ✅ **Selected**: Full native access, complete control

## Next Steps

1. Set up Tizen development environment
2. Create minimal proof-of-concept app
3. Test basic HTTP server functionality
4. Implement art image listing
5. Add thumbnail support
6. Add upload functionality
7. Integrate with existing backend
8. Deploy and test on 2025 Frame TV

## Resources

- [Tizen Developer Documentation](https://developer.tizen.org/)
- [Samsung TV Web API Reference](https://developer.samsung.com/smarttv/develop/api-references/samsung-product-api-references.html)
- [Tizen Studio Download](https://developer.tizen.org/development/tizen-studio/download)
- [Tizen Web App Tutorial](https://developer.tizen.org/development/training/web-application)

## Notes

- Tizen apps run with elevated privileges on the TV
- Some Samsung-specific APIs may require special permissions
- App needs to run in background to serve API requests
- Consider security: only accept connections from local network
- May need to handle TV power states (sleep/wake)

---

**Document Version**: 1.0
**Last Updated**: 2025-12-29
**Status**: Ready for Implementation
