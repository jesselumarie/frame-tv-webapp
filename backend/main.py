from fastapi import FastAPI, UploadFile, File, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import StreamingResponse
from typing import Dict, Any, List
import logging
import os
import json
import time
from collections import deque

from frame_tv_service import frame_tv_service
from config import config

# Configure logging with in-memory storage
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# In-memory log storage for debugging
log_buffer = deque(maxlen=1000)  # Keep last 1000 log entries

class MemoryLogHandler(logging.Handler):
    def emit(self, record):
        log_entry = {
            "timestamp": time.time(),
            "level": record.levelname,
            "name": record.name,
            "message": self.format(record)
        }
        log_buffer.append(log_entry)

# Add memory handler to capture all logs
memory_handler = MemoryLogHandler()
memory_handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))

# Add to all relevant loggers
root_logger = logging.getLogger()
root_logger.addHandler(memory_handler)
logger.addHandler(memory_handler)

# Initialize FastAPI app
app = FastAPI(title="Frame TV Controller API", version="1.0.0")

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    logger.info("Starting Frame TV Controller API")
    
    # Create temp upload directory
    temp_dir = config.get('upload.temp_dir', 'temp_uploads')
    os.makedirs(temp_dir, exist_ok=True)
    
    # Connect to TV once at startup to avoid multiple approval prompts
    logger.info("Skipping Frame TV connection at startup for demo purposes...")
    # try:
    #     frame_tv_service.connect()
    #     logger.info("✅ Startup connection completed")
    # except Exception as e:
    #     logger.warning(f"Startup connection failed: {e}")

@app.get("/")
async def root():
    return {"message": "Frame TV Controller API", "version": "1.0.0"}

@app.post("/tv/connect")
async def connect_tv() -> Dict[str, Any]:
    """Connect to the Frame TV"""
    try:
        success = frame_tv_service.connect()
        if success:
            return {"success": True, "message": "Connected to Frame TV"}
        else:
            return {"success": False, "message": "Failed to connect to Frame TV"}
    except Exception as e:
        logger.error(f"Connection error: {e}")
        raise HTTPException(status_code=500, detail=f"Connection failed: {str(e)}")

@app.post("/tv/disconnect")
async def disconnect_tv() -> Dict[str, Any]:
    """Disconnect from the Frame TV"""
    try:
        frame_tv_service.disconnect()
        return {"success": True, "message": "Disconnected from Frame TV"}
    except Exception as e:
        logger.error(f"Disconnection error: {e}")
        raise HTTPException(status_code=500, detail=f"Disconnection failed: {str(e)}")

@app.get("/tv/status")
async def get_tv_status() -> Dict[str, Any]:
    """Get TV connection and art mode status"""
    try:
        status = frame_tv_service.get_status()
        return status
    except Exception as e:
        logger.error(f"Status error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get status: {str(e)}")

@app.post("/tv/art-mode/toggle")
async def toggle_art_mode() -> Dict[str, Any]:
    """Toggle art mode on/off"""
    try:
        result = frame_tv_service.toggle_art_mode()
        return result
    except Exception as e:
        logger.error(f"Art mode toggle error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to toggle art mode: {str(e)}")

@app.get("/art/images")
async def get_art_images() -> List[Dict[str, Any]]:
    """Get list of available art images"""
    try:
        images = frame_tv_service.get_art_images()
        return images
    except Exception as e:
        logger.error(f"Get images error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get images: {str(e)}")

@app.get("/art/thumbnail/{image_id}")
async def get_thumbnail(image_id: str):
    """Get thumbnail image for a specific image (proxied through backend)"""
    try:
        logger.info(f"Thumbnail request for image ID: {image_id}")
        thumbnail_data = frame_tv_service.get_thumbnail_data(image_id)

        if thumbnail_data:
            return Response(
                content=thumbnail_data,
                media_type="image/jpeg",
                headers={
                    "Cache-Control": "public, max-age=86400",  # Cache for 24 hours
                }
            )
        else:
            # Return 404 if no thumbnail available
            raise HTTPException(status_code=404, detail="Thumbnail not available")

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Thumbnail error for {image_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get thumbnail: {str(e)}")

@app.post("/art/upload")
async def upload_image(file: UploadFile = File(...)) -> Dict[str, Any]:
    """Upload an image to the TV's art collection"""
    try:
        # Validate file type
        allowed_formats = config.get('upload.allowed_formats', ['jpg', 'jpeg', 'png'])
        file_extension = file.filename.split('.')[-1].lower() if file.filename else ''
        
        if file_extension not in allowed_formats:
            raise HTTPException(
                status_code=400, 
                detail=f"File format not supported. Allowed formats: {', '.join(allowed_formats)}"
            )
        
        # Validate file size
        max_size_mb = config.get('upload.max_file_size_mb', 50)
        file_content = await file.read()
        
        if len(file_content) > max_size_mb * 1024 * 1024:
            raise HTTPException(
                status_code=400, 
                detail=f"File too large. Maximum size: {max_size_mb}MB"
            )
        
        # Upload to TV
        result = await frame_tv_service.upload_image(file_content, file.filename)
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Upload error: {e}")
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")

@app.post("/art/select/{image_id}")
async def select_image(image_id: str) -> Dict[str, Any]:
    """Select/display a specific art image"""
    try:
        result = frame_tv_service.select_image(image_id)
        return result
    except Exception as e:
        logger.error(f"Select image error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to select image: {str(e)}")

@app.delete("/art/delete/{image_id}")
async def delete_image(image_id: str) -> Dict[str, Any]:
    """Delete an art image from the TV"""
    try:
        result = frame_tv_service.delete_image(image_id)
        return result
    except Exception as e:
        logger.error(f"Delete image error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to delete image: {str(e)}")

@app.post("/art/matte/{image_id}")
async def change_matte(image_id: str, matte: str = "none") -> Dict[str, Any]:
    """Change the matte (frame/border) for an image

    Args:
        image_id: The content ID of the image
        matte: Matte type - "none" for full screen, "shadowbox_polar", "flexible_polar", etc.
    """
    try:
        result = frame_tv_service.change_matte(image_id, matte)
        return result
    except Exception as e:
        logger.error(f"Change matte error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to change matte: {str(e)}")

@app.get("/art/mattes")
async def get_matte_list() -> Dict[str, Any]:
    """Get available matte types"""
    try:
        result = frame_tv_service.get_matte_list()
        return result
    except Exception as e:
        logger.error(f"Get matte list error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get matte list: {str(e)}")

@app.post("/art/slideshow")
async def set_slideshow(enabled: bool = True, duration: int = 5, shuffle: bool = True) -> Dict[str, Any]:
    """Enable or disable slideshow mode for art images

    Args:
        enabled: Whether to enable slideshow
        duration: Minutes between image changes (5, 10, 15, 30, 60, etc.)
        shuffle: Whether to shuffle images randomly
    """
    try:
        result = frame_tv_service.set_slideshow(enabled, duration, shuffle)
        return result
    except Exception as e:
        logger.error(f"Slideshow error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to set slideshow: {str(e)}")

@app.get("/art/slideshow")
async def get_slideshow_status() -> Dict[str, Any]:
    """Get current slideshow status"""
    try:
        result = frame_tv_service.get_slideshow_status()
        return result
    except Exception as e:
        logger.error(f"Get slideshow status error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get slideshow status: {str(e)}")

@app.get("/art/test")
async def test_art_api() -> Dict[str, Any]:
    """Test art API directly"""
    try:
        if not frame_tv_service.connected or not frame_tv_service.art_mode_supported:
            return {"success": False, "message": "TV not connected or art mode not supported"}
        
        logger.info("Testing art API...")
        
        # Test basic art mode support
        art_supported = frame_tv_service.websocket.tv.art().supported() if frame_tv_service.websocket.tv else False
        logger.info(f"Art mode supported: {art_supported}")
        
        # Test art mode status
        try:
            current_art = frame_tv_service.websocket.tv.art().get_current() if frame_tv_service.websocket.tv else None
            logger.info(f"Current art info: {current_art}")
        except Exception as e:
            logger.warning(f"Get current art failed: {e}")
            current_art = None
        
        # Test available art with detailed error handling
        available_art = None
        error_details = None
        try:
            logger.info("Calling available() method...")
            if frame_tv_service.websocket.tv:
                available_art = frame_tv_service.websocket.tv.art().available()
                logger.info(f"Available art response type: {type(available_art)}")
                logger.info(f"Available art response: {available_art}")
            else:
                error_details = "WebSocket TV connection not available"
        except Exception as e:
            error_details = str(e)
            logger.error(f"Available art failed: {e}")
        
        return {
            "success": True,
            "art_supported": art_supported,
            "current_art": current_art,
            "available_art": available_art,
            "available_art_count": len(available_art) if available_art else 0,
            "error_details": error_details
        }
        
    except Exception as e:
        logger.error(f"Art API test error: {e}")
        return {"success": False, "message": str(e)}

@app.get("/debug/logs")
async def get_debug_logs() -> List[Dict[str, Any]]:
    """Get recent debug logs"""
    return list(log_buffer)

@app.get("/debug/logs/stream")
async def stream_debug_logs():
    """Stream debug logs in real-time"""
    def generate_logs():
        # Send existing logs first
        for log_entry in log_buffer:
            yield f"data: {json.dumps(log_entry)}\n\n"
        
        # Then stream new logs
        last_sent = len(log_buffer)
        while True:
            current_size = len(log_buffer)
            if current_size > last_sent:
                # Send new log entries
                for i in range(last_sent, current_size):
                    if i < len(log_buffer):
                        yield f"data: {json.dumps(log_buffer[i])}\n\n"
                last_sent = current_size
            time.sleep(0.1)  # Check for new logs every 100ms
    
    return StreamingResponse(
        generate_logs(),
        media_type="text/plain",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Content-Type": "text/event-stream"
        }
    )

@app.get("/settings")
async def get_settings() -> Dict[str, Any]:
    """Get current settings"""
    return config.settings

@app.put("/settings")
async def update_settings(settings: Dict[str, Any]) -> Dict[str, Any]:
    """Update settings"""
    try:
        # Disconnect if TV settings are being changed
        if 'tv' in settings and frame_tv_service.connected:
            frame_tv_service.disconnect()
        
        config.save_settings(settings)
        return {"success": True, "message": "Settings updated"}
    except Exception as e:
        logger.error(f"Settings update error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to update settings: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")