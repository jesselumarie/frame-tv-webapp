import os
import logging
from typing import List, Dict, Optional, Any
from smartthings_service import smartthings_service
from frame_tv_service import frame_tv_service
from config import config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class HybridTVService:
    """
    Hybrid service that combines SmartThings REST API and WebSocket API
    - SmartThings: Basic TV control (power, volume, status) - Rock solid
    - WebSocket: Art mode functionality only - Minimal usage
    - HTTP Direct: Thumbnails - Most reliable
    """
    
    def __init__(self):
        self.smartthings = smartthings_service
        self.websocket = frame_tv_service
        self.connected = False
        self.art_mode_supported = False

    def connect(self) -> bool:
        """Connect using hybrid approach"""
        try:
            logger.info("🔗 Connecting via Hybrid Service (SmartThings + WebSocket)")
            
            # First, try SmartThings connection for basic TV control
            smartthings_connected = self.smartthings.connect()
            if smartthings_connected:
                logger.info("✅ SmartThings connection successful")
                self.connected = True
                
                # Check if WebSocket is needed for art mode
                try:
                    # Try a quick WebSocket connection to check art mode support
                    websocket_connected = self.websocket.connect()
                    if websocket_connected:
                        logger.info("✅ WebSocket connection successful - Art mode available")
                        self.art_mode_supported = self.websocket.art_mode_supported
                    else:
                        logger.warning("⚠️ WebSocket connection failed - Art mode unavailable")
                        self.art_mode_supported = False
                except Exception as e:
                    logger.warning(f"⚠️ WebSocket connection error: {e} - Art mode unavailable")
                    self.art_mode_supported = False
                
                return True
            else:
                logger.error("❌ SmartThings connection failed")
                # Fallback to WebSocket only
                logger.info("🔄 Falling back to WebSocket-only mode")
                websocket_connected = self.websocket.connect()
                if websocket_connected:
                    logger.info("✅ WebSocket fallback successful")
                    self.connected = True
                    self.art_mode_supported = self.websocket.art_mode_supported
                    return True
                else:
                    logger.error("❌ All connection methods failed")
                    return False
                    
        except Exception as e:
            logger.error(f"Hybrid connection failed: {e}")
            return False

    def disconnect(self):
        """Disconnect both services"""
        self.smartthings.disconnect()
        self.websocket.disconnect()
        self.connected = False
        self.art_mode_supported = False

    def get_status(self) -> Dict[str, Any]:
        """Get comprehensive TV status"""
        try:
            # Primary status from SmartThings (more reliable)
            if self.smartthings.connected:
                st_status = self.smartthings.get_status()
                
                # Add art mode status if WebSocket is available
                art_mode_status = False
                current_image = None
                
                if self.art_mode_supported and self.websocket.connected:
                    try:
                        ws_status = self.websocket.get_status()
                        art_mode_status = ws_status.get('art_mode', False)
                        current_image = ws_status.get('current_image')
                    except Exception as e:
                        logger.warning(f"Failed to get art mode status: {e}")
                
                return {
                    "connected": st_status.get('connected', False),
                    "power": st_status.get('power', 'unknown'),
                    "volume": st_status.get('volume', 0),
                    "muted": st_status.get('muted', False),
                    "artMode": art_mode_status,
                    "art_mode_supported": self.art_mode_supported,
                    "currentImage": current_image,
                    "connection_type": "hybrid"
                }
            else:
                # Fallback to WebSocket status
                if self.websocket.connected:
                    ws_status = self.websocket.get_status()
                    return {
                        "connected": ws_status.get('connected', False),
                        "power": "unknown",
                        "volume": 0,
                        "muted": False,
                        "artMode": ws_status.get('art_mode', False),
                        "art_mode_supported": ws_status.get('art_mode_supported', False),
                        "currentImage": ws_status.get('current_image'),
                        "connection_type": "websocket_fallback"
                    }
                else:
                    return {
                        "connected": False,
                        "power": "unknown",
                        "volume": 0,
                        "muted": False,
                        "artMode": False,
                        "art_mode_supported": False,
                        "currentImage": None,
                        "connection_type": "disconnected"
                    }
                    
        except Exception as e:
            logger.error(f"Failed to get hybrid status: {e}")
            return {
                "connected": False,
                "power": "unknown",
                "volume": 0,
                "muted": False,
                "artMode": False,
                "art_mode_supported": False,
                "currentImage": None,
                "connection_type": "error"
            }

    def power_on(self) -> Dict[str, Any]:
        """Turn TV on using best available method"""
        try:
            if self.smartthings.connected:
                success = self.smartthings.power_on()
                return {
                    "success": success,
                    "message": "TV powered on via SmartThings" if success else "Failed to power on via SmartThings",
                    "method": "smartthings"
                }
            elif self.websocket.connected:
                # Use WebSocket power control as fallback
                # This would require implementing power control in the WebSocket service
                return {
                    "success": False,
                    "message": "Power control not available in WebSocket mode",
                    "method": "websocket_fallback"
                }
            else:
                return {
                    "success": False,
                    "message": "No connection available",
                    "method": "none"
                }
        except Exception as e:
            logger.error(f"Power on failed: {e}")
            return {"success": False, "message": f"Power on error: {str(e)}", "method": "error"}

    def power_off(self) -> Dict[str, Any]:
        """Turn TV off using best available method"""
        try:
            if self.smartthings.connected:
                success = self.smartthings.power_off()
                return {
                    "success": success,
                    "message": "TV powered off via SmartThings" if success else "Failed to power off via SmartThings",
                    "method": "smartthings"
                }
            elif self.websocket.connected:
                # Use WebSocket power control as fallback
                return {
                    "success": False,
                    "message": "Power control not available in WebSocket mode",
                    "method": "websocket_fallback"
                }
            else:
                return {
                    "success": False,
                    "message": "No connection available",
                    "method": "none"
                }
        except Exception as e:
            logger.error(f"Power off failed: {e}")
            return {"success": False, "message": f"Power off error: {str(e)}", "method": "error"}

    def toggle_art_mode(self) -> Dict[str, Any]:
        """Toggle art mode using WebSocket (only available method)"""
        if not self.art_mode_supported:
            return {
                "success": False,
                "message": "Art mode not supported or WebSocket not available",
                "method": "unavailable"
            }
        
        try:
            result = self.websocket.toggle_art_mode()
            result["method"] = "websocket"
            return result
        except Exception as e:
            logger.error(f"Art mode toggle failed: {e}")
            return {
                "success": False,
                "message": f"Art mode toggle error: {str(e)}",
                "method": "error"
            }

    def get_art_images(self) -> List[Dict[str, Any]]:
        """Get art images using WebSocket"""
        if not self.art_mode_supported:
            logger.warning("Art mode not supported")
            return []
        
        try:
            return self.websocket.get_art_images()
        except Exception as e:
            logger.error(f"Failed to get art images: {e}")
            return []

    def get_thumbnail(self, image_id: str) -> str:
        """Get thumbnail using the most reliable method (HTTP direct)"""
        if not self.art_mode_supported:
            return ""
        
        try:
            return self.websocket.get_thumbnail(image_id)
        except Exception as e:
            logger.error(f"Failed to get thumbnail: {e}")
            return ""

    async def upload_image(self, file_content: bytes, filename: str) -> Dict[str, Any]:
        """Upload image using WebSocket"""
        if not self.art_mode_supported:
            return {
                "success": False,
                "message": "Art mode not supported",
                "method": "unavailable"
            }
        
        try:
            result = await self.websocket.upload_image(file_content, filename)
            result["method"] = "websocket"
            return result
        except Exception as e:
            logger.error(f"Image upload failed: {e}")
            return {
                "success": False,
                "message": f"Upload error: {str(e)}",
                "method": "error"
            }

    def select_image(self, image_id: str) -> Dict[str, Any]:
        """Select image using WebSocket"""
        if not self.art_mode_supported:
            return {
                "success": False,
                "message": "Art mode not supported",
                "method": "unavailable"
            }
        
        try:
            result = self.websocket.select_image(image_id)
            result["method"] = "websocket"
            return result
        except Exception as e:
            logger.error(f"Image selection failed: {e}")
            return {
                "success": False,
                "message": f"Selection error: {str(e)}",
                "method": "error"
            }

    def delete_image(self, image_id: str) -> Dict[str, Any]:
        """Delete image using WebSocket"""
        if not self.art_mode_supported:
            return {
                "success": False,
                "message": "Art mode not supported",
                "method": "unavailable"
            }
        
        try:
            result = self.websocket.delete_image(image_id)
            result["method"] = "websocket"
            return result
        except Exception as e:
            logger.error(f"Image deletion failed: {e}")
            return {
                "success": False,
                "message": f"Deletion error: {str(e)}",
                "method": "error"
            }

    def set_volume(self, volume: int) -> Dict[str, Any]:
        """Set volume using SmartThings"""
        try:
            if self.smartthings.connected:
                success = self.smartthings.set_volume(volume)
                return {
                    "success": success,
                    "message": f"Volume set to {volume}" if success else "Failed to set volume",
                    "method": "smartthings"
                }
            else:
                return {
                    "success": False,
                    "message": "SmartThings not connected",
                    "method": "unavailable"
                }
        except Exception as e:
            logger.error(f"Set volume failed: {e}")
            return {
                "success": False,
                "message": f"Volume error: {str(e)}",
                "method": "error"
            }

# Global hybrid service instance
hybrid_tv_service = HybridTVService()