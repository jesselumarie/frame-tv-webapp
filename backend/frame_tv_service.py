import os
import logging
from typing import List, Dict, Optional, Any
from samsungtvws import SamsungTVWS
from config import config
from PIL import Image
import tempfile
import aiofiles
import concurrent.futures

# Enable DEBUG logging for samsungtvws to see WebSocket traffic
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)
logging.getLogger('samsungtvws').setLevel(logging.DEBUG)
logging.getLogger('websocket').setLevel(logging.DEBUG)

import threading
import time

class FrameTVService:
    def __init__(self):
        self.tv = None
        self.connected = False
        self.art_mode_supported = False
        self._connection_lock = threading.Lock()  # Thread-safe connection lock
        self._operation_count = 0  # Track active operations
        self._last_health_check = 0  # Track last health check time
        self._health_check_interval = 30  # Health check every 30 seconds
        self._last_connection_attempt = 0  # Track last connection attempt
        self._connection_cooldown = 60  # Minimum seconds between connection attempts
        self._failed_attempts = 0  # Track consecutive failed attempts
        self._max_failed_attempts = 3  # Max failed attempts before longer cooldown
        self._backoff_time = 300  # 5 minute backoff after max failures

    def connect(self) -> bool:
        """Connect to Samsung Frame TV"""
        # If already connected, return success
        if self.connected and self.tv:
            logger.info("Already connected to TV")
            return True

        # Check cooldown period to prevent excessive connection attempts
        current_time = time.time()
        time_since_last_attempt = current_time - self._last_connection_attempt

        # Determine required cooldown based on failed attempts
        required_cooldown = self._backoff_time if self._failed_attempts >= self._max_failed_attempts else self._connection_cooldown

        if time_since_last_attempt < required_cooldown:
            remaining_cooldown = required_cooldown - time_since_last_attempt
            logger.info(f"Connection cooldown active. {remaining_cooldown:.1f}s remaining. Failed attempts: {self._failed_attempts}")
            return False

        # Use proper thread lock instead of boolean flag
        if not self._connection_lock.acquire(blocking=False):
            logger.info("Connection attempt already in progress")
            return False
        try:
            self._last_connection_attempt = current_time

            tv_ip = config.get('tv.ip_address')
            tv_port = config.get('tv.port', 8002)
            tv_name = config.get('tv.name', 'FrameTVWebApp')
            timeout = config.get('tv.timeout', 10)

            logger.info(f"Connecting to TV at {tv_ip}:{tv_port} (attempt after {self._failed_attempts} failures)")

            # Get token from config or generate new one
            tv_token = config.get('tv.token', None)
            
            # Initialize TV connection
            if tv_token:
                logger.info(f"Using configured token: {tv_token[:8]}...")
                # Create connection with longer timeout and connection reuse
                self.tv = SamsungTVWS(
                    host=tv_ip,
                    port=tv_port,
                    name=tv_name,
                    timeout=60,  # Extended timeout for 2025 TV
                    token=tv_token
                )
                # Force immediate connection to avoid multiple pairing attempts
                try:
                    self.tv.open()
                    logger.info("✅ WebSocket connection established with token")
                except Exception as e:
                    logger.warning(f"WebSocket pre-connection failed: {e}")
            else:
                logger.info("No token configured, using auto-generated token")
                # Create a custom token handler to save tokens automatically
                
                class TokenSavingTVWS(SamsungTVWS):
                    def __init__(self, *args, **kwargs):
                        super().__init__(*args, **kwargs)
                        self._original_token = None
                    
                    def _process_callback(self, *args, **kwargs):
                        result = super()._process_callback(*args, **kwargs)
                        # Check if token was generated
                        if hasattr(self, 'token') and self.token and self.token != self._original_token:
                            logger.info(f"🔑 TOKEN GENERATED: {self.token[:8]}...")
                            # Save immediately
                            current_settings = config.settings.copy()
                            if 'tv' not in current_settings:
                                current_settings['tv'] = {}
                            current_settings['tv']['token'] = self.token
                            config.save_settings(current_settings)
                            logger.info("✅ Token saved successfully!")
                            self._original_token = self.token
                        return result
                
                self.tv = TokenSavingTVWS(
                    host=tv_ip,
                    port=tv_port,
                    name=tv_name,
                    timeout=timeout
                )

            # Test connection
            info = self.tv.rest_device_info()
            if info:
                logger.info(f"Connected to TV: {info.get('name', 'Unknown')}")
                self.connected = True
                
                # Check art mode support
                self.art_mode_supported = self.tv.art().supported()
                logger.info(f"Art mode supported: {self.art_mode_supported}")
                
                # Force token generation with a simple WebSocket operation
                try:
                    # This will trigger token generation if needed
                    time.sleep(1)  # Give TV time to process
                    
                    # Check if token was generated after connection
                    if hasattr(self.tv, 'token') and self.tv.token:
                        logger.info(f"🔑 TOKEN FOUND: {self.tv.token[:8]}...")
                        current_settings = config.settings.copy()
                        if 'tv' not in current_settings:
                            current_settings['tv'] = {}
                        current_settings['tv']['token'] = self.tv.token
                        config.save_settings(current_settings)
                        logger.info("✅ Token saved to settings!")
                except Exception as e:
                    logger.warning(f"Token save attempt failed: {e}")

                # Reset failed attempts on successful connection
                self._failed_attempts = 0
                logger.info(f"Connection successful! Failed attempts reset to 0")
                return True
            else:
                logger.error("Failed to get TV info")
                self._failed_attempts += 1
                logger.warning(f"Connection failed. Failed attempts: {self._failed_attempts}")
                return False

        except Exception as e:
            logger.error(f"Connection failed: {str(e)}")
            self.connected = False
            self._failed_attempts += 1
            logger.warning(f"Connection failed. Failed attempts: {self._failed_attempts}")
            return False
        finally:
            self._connection_lock.release()

    def _save_token_if_new(self):
        """Save token to config if it was auto-generated"""
        logger.info("_save_token_if_new called")
        tv_token = config.get('tv.token', None)
        logger.info(f"Current stored token: {tv_token}")
        logger.info(f"TV has token attr: {hasattr(self.tv, 'token') if self.tv else False}")
        
        if self.tv and hasattr(self.tv, 'token'):
            logger.info(f"TV token value: {self.tv.token}")
            
            # Check if token exists and is different from stored token
            if self.tv.token and self.tv.token != tv_token:
                logger.info(f"Saving new token: {self.tv.token[:8]}...")
                current_settings = config.settings.copy()
                if 'tv' not in current_settings:
                    current_settings['tv'] = {}
                current_settings['tv']['token'] = self.tv.token
                config.save_settings(current_settings)
                logger.info("Token saved successfully")
                return True
        
        logger.info("Token not saved - conditions not met")
        return False

    def _can_attempt_connection(self) -> bool:
        """Check if connection attempt is allowed based on cooldown"""
        current_time = time.time()
        time_since_last_attempt = current_time - self._last_connection_attempt
        required_cooldown = self._backoff_time if self._failed_attempts >= self._max_failed_attempts else self._connection_cooldown
        return time_since_last_attempt >= required_cooldown

    def disconnect(self):
        """Disconnect from TV"""
        self.tv = None
        self.connected = False
        self.art_mode_supported = False

    def _health_check(self) -> bool:
        """Perform a quick health check on the connection"""
        if not self.tv or not self.connected:
            return False
        
        try:
            # Quick REST API call - doesn't trigger approval prompts
            info = self.tv.rest_device_info()
            return info is not None
        except:
            return False
    
    def _ensure_healthy_connection(self):
        """Ensure connection is healthy, reconnect if needed"""
        current_time = time.time()

        # Only check health periodically to avoid spam
        if current_time - self._last_health_check < self._health_check_interval:
            return

        self._last_health_check = current_time

        if not self._health_check():
            if self._can_attempt_connection():
                logger.info("Health check failed, attempting reconnection...")
                self.connected = False
                self.connect()
            else:
                logger.debug("Health check failed, but connection cooldown active - skipping reconnection")

    def get_status(self) -> Dict[str, Any]:
        """Get TV connection and art mode status"""
        # Ensure connection is healthy before proceeding
        self._ensure_healthy_connection()
        
        if not self.tv:
            return {
                "connected": False,
                "art_mode": False,
                "art_mode_supported": False,
                "current_image": None
            }

        # Try to save token if it becomes available
        self._save_token_if_new()

        try:
            # Check if art mode is currently active
            art_mode_active = False
            current_image = None

            if self.art_mode_supported:
                try:
                    current_art = self.tv.art().get_current()
                    art_mode_active = current_art is not None
                    if current_art:
                        current_image = current_art.get('content_id') or current_art.get('image_id')
                except Exception as e:
                    logger.warning(f"Could not get current art info: {e}")

            return {
                "connected": self.connected,
                "art_mode": art_mode_active,
                "art_mode_supported": self.art_mode_supported,
                "current_image": current_image
            }
        except Exception as e:
            logger.error(f"Failed to get status: {e}")
            return {
                "connected": self.connected,
                "art_mode": False,
                "art_mode_supported": self.art_mode_supported,
                "current_image": None
            }

    def toggle_art_mode(self) -> Dict[str, Any]:
        """Toggle art mode on/off"""
        logger.info("toggle_art_mode called")
        if not self.connected or not self.tv:
            return {"success": False, "message": "Not connected to TV"}

        if not self.art_mode_supported:
            return {"success": False, "message": "Art mode not supported on this TV"}

        try:
            # Get current status
            status = self.get_status()
            current_art_mode = status.get("art_mode", False)

            if current_art_mode:
                # Turn off art mode (go to regular TV mode)
                self.tv.send_key("KEY_POWER")  # This should exit art mode
            else:
                # Enter art mode
                # Method varies by TV model, try a few approaches
                try:
                    # Try the art mode key first
                    self.tv.send_key("KEY_AMBIENT")
                except:
                    try:
                        # Fallback: use power key if TV is on
                        self.tv.send_key("KEY_POWER")
                    except:
                        pass

            # Save token after successful WebSocket operation
            self._save_token_if_new()
            return {"success": True, "message": f"Art mode {'disabled' if current_art_mode else 'enabled'}"}

        except Exception as e:
            logger.error(f"Failed to toggle art mode: {e}")
            return {"success": False, "message": f"Failed to toggle art mode: {str(e)}"}

    def get_art_images(self) -> List[Dict[str, Any]]:
        """Get list of available art images on the TV"""
        # Ensure connection is healthy before proceeding
        self._ensure_healthy_connection()
        
        if not self.tv or not self.art_mode_supported:
            logger.warning("Cannot get art images - TV not connected or art mode not supported")
            return []

        try:
            # Ensure TV is in art mode first - critical for art collection to work
            logger.info("Ensuring TV is in art mode before art collection...")
            try:
                # Try to get current art status to see if art mode is active
                current_art = self.tv.art().get_current()
                if not current_art:
                    logger.info("TV not in art mode, attempting to activate art mode...")
                    # Send key to enter art mode
                    self.tv.send_key("KEY_AMBIENT")
                    # Give TV time to switch to art mode
                    time.sleep(2)
            except Exception as e:
                logger.warning(f"Could not ensure art mode: {e}")
            
            # Try to reconnect before getting art (common issue with Samsung TVs)
            logger.info("Attempting to get art collection...")
            
            # Use a shorter timeout for art operations
            old_timeout = getattr(self.tv, '_timeout', 10)
            if hasattr(self.tv, '_timeout'):
                self.tv._timeout = 8
            
            available_art = []
            retry_count = 3
            
            for attempt in range(retry_count):
                try:
                    logger.info(f"Art collection attempt {attempt + 1}/{retry_count}")
                    available_art = self.tv.art().available()
                    if available_art is not None:
                        break
                except Exception as e:
                    logger.warning(f"Art collection attempt {attempt + 1} failed: {e}")
                    if attempt < retry_count - 1:
                        logger.info("Retrying art collection...")
                        # Brief pause before retry
                        time.sleep(1)
                    else:
                        logger.error("All art collection attempts failed")
                        
            # Restore original timeout
            if hasattr(self.tv, '_timeout'):
                self.tv._timeout = old_timeout
            
            if not available_art:
                logger.warning("No art collection retrieved from TV - using fallback strategy")
                # Fallback: Return some default Samsung Frame TV art that should exist
                fallback_images = [
                    {
                        "id": "SAM-1001", 
                        "name": "Samsung Art 1",
                        "url": f"http://{config.get('tv.ip_address')}:8001/api/v2/channels/com.samsung.art-app/thumbnail/SAM-1001",
                        "thumbnail": f"http://{config.get('tv.ip_address')}:8001/api/v2/channels/com.samsung.art-app/thumbnail/SAM-1001",
                        "selected": False,
                        "type": "built-in",
                        "is_built_in": True,
                        "metadata": {"content_id": "SAM-1001", "title": "Samsung Art 1"}
                    },
                    {
                        "id": "SAM-1002", 
                        "name": "Samsung Art 2",
                        "url": f"http://{config.get('tv.ip_address')}:8001/api/v2/channels/com.samsung.art-app/thumbnail/SAM-1002",
                        "thumbnail": f"http://{config.get('tv.ip_address')}:8001/api/v2/channels/com.samsung.art-app/thumbnail/SAM-1002",
                        "selected": False,
                        "type": "built-in",
                        "is_built_in": True,
                        "metadata": {"content_id": "SAM-1002", "title": "Samsung Art 2"}
                    }
                ]
                logger.info(f"Returning {len(fallback_images)} fallback art images")
                return fallback_images
            
            # Debug logging for art collection
            logger.info(f"Total art items found: {len(available_art)}")
            
            images = []
            built_in_count = 0
            uploaded_count = 0

            for i, art_item in enumerate(available_art):
                content_id = art_item.get('content_id') or art_item.get('image_id', f"unknown_{i}")
                title = art_item.get('title', art_item.get('file_name', f"Image {i + 1}"))
                
                # Determine if this is built-in Samsung art or uploaded
                is_built_in = content_id.startswith('SAM-') or 'samsung' in title.lower()
                if is_built_in:
                    built_in_count += 1
                else:
                    uploaded_count += 1
                
                # Log each art item for debugging
                logger.info(f"Art {i+1}: ID={content_id}, Title={title}, Built-in={is_built_in}")
                
                # Skip thumbnail retrieval in bulk - will be done separately
                thumbnail_url = ""
                
                # Extract additional metadata
                art_type = "built-in" if is_built_in else "uploaded"
                
                images.append({
                    "id": content_id,
                    "name": title,
                    "url": thumbnail_url,
                    "thumbnail": thumbnail_url,
                    "selected": False,  # Will be updated based on current image
                    "type": art_type,
                    "is_built_in": is_built_in,
                    "metadata": art_item
                })

            logger.info(f"Art collection summary: {built_in_count} built-in, {uploaded_count} uploaded")

            # Skip current image detection for now to avoid additional timeouts
            # This can be added back once the basic art retrieval is working

            # Save token after successful WebSocket operation
            self._save_token_if_new()
            
            return images

        except Exception as e:
            logger.error(f"Failed to get art images: {e}")
            return []
    
    def _get_thumbnail_with_timeout(self, tv_instance, image_id: str, timeout: int = 3) -> str:
        """Get thumbnail with timeout using threading"""
        def get_thumbnail_task():
            try:
                return tv_instance.art().get_thumbnail(image_id)
            except Exception as e:
                logger.warning(f"Thumbnail task failed for {image_id}: {e}")
                return None

        with concurrent.futures.ThreadPoolExecutor() as executor:
            future = executor.submit(get_thumbnail_task)
            try:
                result = future.result(timeout=timeout)
                return result if result else ""
            except concurrent.futures.TimeoutError:
                logger.warning(f"Thumbnail request timed out after {timeout}s for {image_id}")
                return ""
            except Exception as e:
                logger.warning(f"Thumbnail request failed for {image_id}: {e}")
                return ""

    def _get_thumbnail_list_2025(self, content_id_list):
        """Get thumbnails using the library's built-in method"""
        import json

        if isinstance(content_id_list, str):
            content_id_list = [content_id_list]

        logger.info(f"Fetching thumbnails for {len(content_id_list)} images using library method...")

        # Use the library's built-in get_thumbnail_list method which handles SSL properly
        try:
            result = self.tv.art().get_thumbnail_list(content_id_list)
            if result:
                logger.info(f"✅ Successfully retrieved {len(result)} thumbnails")
            return result
        except Exception as e:
            logger.warning(f"get_thumbnail_list failed: {e}")
            # Try individual get_thumbnail as fallback
            result = {}
            for content_id in content_id_list:
                try:
                    thumb_data = self.tv.art().get_thumbnail(content_id)
                    if thumb_data:
                        result[content_id] = thumb_data if isinstance(thumb_data, bytearray) else bytearray(thumb_data)
                        logger.info(f"✅ Got thumbnail for {content_id}")
                except Exception as inner_e:
                    logger.warning(f"get_thumbnail failed for {content_id}: {inner_e}")
            return result if result else None

    def _generate_placeholder_thumbnail(self, image_id: str) -> bytes:
        """Generate a placeholder thumbnail image when TV doesn't provide one"""
        from PIL import Image, ImageDraw, ImageFont
        from io import BytesIO

        # Create a 400x300 placeholder image
        width, height = 400, 300
        img = Image.new('RGB', (width, height), color=(45, 45, 48))
        draw = ImageDraw.Draw(img)

        # Draw a border
        border_color = (80, 80, 85)
        draw.rectangle([10, 10, width-10, height-10], outline=border_color, width=2)

        # Add text
        text_color = (180, 180, 185)

        # Try to use a default font, fallback to basic if not available
        try:
            font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 20)
            small_font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 14)
        except:
            font = ImageFont.load_default()
            small_font = ImageFont.load_default()

        # Draw main text
        main_text = "Art Image"
        bbox = draw.textbbox((0, 0), main_text, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        x = (width - text_width) // 2
        y = (height - text_height) // 2 - 20
        draw.text((x, y), main_text, fill=text_color, font=font)

        # Draw image ID below
        id_text = f"ID: {image_id}"
        bbox = draw.textbbox((0, 0), id_text, font=small_font)
        id_width = bbox[2] - bbox[0]
        x = (width - id_width) // 2
        draw.text((x, y + 40), id_text, fill=text_color, font=small_font)

        # Draw info text
        info_text = "(Thumbnail unavailable)"
        bbox = draw.textbbox((0, 0), info_text, font=small_font)
        info_width = bbox[2] - bbox[0]
        x = (width - info_width) // 2
        draw.text((x, y + 60), info_text, fill=(150, 150, 155), font=small_font)

        # Convert to JPEG bytes
        buffer = BytesIO()
        img.save(buffer, format='JPEG', quality=85)
        return buffer.getvalue()

    def get_thumbnail(self, image_id: str) -> str:
        """Get thumbnail URL for a specific image using REST API"""
        if not self.connected or not self.art_mode_supported:
            logger.warning(f"Cannot get thumbnail for {image_id} - TV not connected or art mode not supported")
            return ""

        logger.info(f"Generating thumbnail URL for image ID: {image_id}")

        try:
            # Samsung Frame TV serves thumbnails via REST API
            # Try multiple URL patterns as different TV models use different endpoints
            tv_ip = config.get('tv.ip_address')

            # Pattern 1: Standard art mode content endpoint
            thumbnail_url = f"http://{tv_ip}:8001/api/v2/media/artmode/content/{image_id}/thumbnail"
            logger.info(f"Generated thumbnail URL: {thumbnail_url}")
            return thumbnail_url

        except Exception as e:
            logger.warning(f"Thumbnail URL generation FAILED: {e}")
            return ""

    def get_thumbnail_data(self, image_id: str) -> bytes:
        """Fetch full-size image data from TV using WebSocket API"""
        if not self.connected or not self.tv or not self.art_mode_supported:
            logger.warning(f"Cannot get image for {image_id} - TV not connected or art mode not supported")
            return b""

        logger.info(f"Fetching full-size image data for image ID: {image_id}")

        try:
            # Strategy 1: Try patched get_thumbnail_list with 2025 TV key support
            def download_image():
                try:
                    logger.info(f"Attempting patched get_thumbnail_list for {image_id}")
                    # Use custom implementation with key authentication for 2025 TVs
                    result = self._get_thumbnail_list_2025([image_id])
                    if result and len(result) > 0:
                        # Result is a dict like {'imageid.jpg': bytearray(...)}
                        # Get the first (and only) value
                        image_data = next(iter(result.values()))
                        logger.info(f"SUCCESS: Got thumbnail {len(image_data)} bytes via 2025 method")
                        return bytes(image_data)  # Convert bytearray to bytes
                    return None
                except Exception as e:
                    logger.warning(f"Patched get_thumbnail_list failed: {e}")
                    import traceback
                    logger.error(traceback.format_exc())
                    return None

            # Use threading with timeout for WebSocket call
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(download_image)
                try:
                    result = future.result(timeout=10)  # 10 second timeout (2025 TV won't respond anyway)
                    if result:
                        return result
                except concurrent.futures.TimeoutError:
                    logger.warning(f"WebSocket download timed out after 10s for {image_id}")
                except Exception as e:
                    logger.warning(f"WebSocket download error: {e}")

            # Strategy 2: Try REST API endpoints as fallback
            logger.info("Trying REST API fallback...")
            import requests
            tv_ip = config.get('tv.ip_address')

            url_patterns = [
                f"http://{tv_ip}:8001/api/v2/media/artmode/content/{image_id}",
                f"http://{tv_ip}:8001/api/v2/media/artmode/content/{image_id}/file",
            ]

            for url in url_patterns:
                try:
                    logger.info(f"Trying REST URL: {url}")
                    response = requests.get(url, timeout=5, verify=False)

                    if response.status_code == 200 and len(response.content) > 1000:
                        content_type = response.headers.get('content-type', '')
                        if 'image' in content_type:
                            logger.info(f"SUCCESS: Got {len(response.content)} bytes from REST API")
                            return response.content

                except requests.exceptions.RequestException as e:
                    logger.debug(f"REST URL {url} failed: {e}")
                    continue

            logger.warning(f"All download methods failed for {image_id}, returning placeholder")
            # Return placeholder thumbnail when TV doesn't respond (2025 Frame TV issue)
            return self._generate_placeholder_thumbnail(image_id)

        except Exception as e:
            logger.error(f"Image fetch FAILED: {e}")
            import traceback
            logger.error(traceback.format_exc())
            # Return placeholder even on unexpected errors
            return self._generate_placeholder_thumbnail(image_id)

    async def upload_image(self, file_content: bytes, filename: str) -> Dict[str, Any]:
        """Upload an image to the TV"""
        logger.info(f"Uploading image: {filename} ({len(file_content)} bytes)")

        if not self.connected or not self.tv or not self.art_mode_supported:
            return {"success": False, "message": "TV not connected or art mode not supported"}

        try:
            # Save file content to temporary file
            import tempfile
            import os
            import asyncio

            with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(filename)[1]) as tmp_file:
                tmp_file.write(file_content)
                tmp_path = tmp_file.name

            try:
                logger.info(f"Temporary file created at: {tmp_path}")
                logger.info("Uploading to TV via art API...")

                # Use sync upload in thread pool to avoid blocking
                def do_upload():
                    try:
                        # Determine file type
                        file_type = "png" if filename.lower().endswith('.png') else "jpeg"

                        # Upload using sync API (works better with 2025 TV)
                        # Use matte='none' for full-screen display without borders
                        result = self.tv.art().upload(tmp_path, matte='none', portrait_matte='none', file_type=file_type)
                        logger.info(f"Upload result: {result}")
                        return result
                    except Exception as e:
                        logger.error(f"Upload thread error: {e}")
                        raise

                # Run in executor to avoid blocking
                loop = asyncio.get_event_loop()
                content_id = await loop.run_in_executor(None, do_upload)

                if content_id:
                    logger.info(f"✅ Upload successful! Content ID: {content_id}")
                    return {
                        "success": True,
                        "message": f"Image uploaded successfully to Frame TV",
                        "content_id": content_id if isinstance(content_id, str) else None
                    }
                else:
                    return {"success": False, "message": "Upload failed - no content ID returned"}

            finally:
                # Clean up temp file
                if os.path.exists(tmp_path):
                    os.unlink(tmp_path)
                    logger.info(f"Cleaned up temporary file: {tmp_path}")

        except Exception as e:
            logger.error(f"Upload failed: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return {"success": False, "message": f"Upload error: {str(e)}"}

    def set_slideshow(self, enabled: bool = True, duration: int = 5, shuffle: bool = True) -> Dict[str, Any]:
        """Enable or disable slideshow mode"""
        logger.info(f"Setting slideshow: enabled={enabled}, duration={duration}min, shuffle={shuffle}")

        if not self.connected or not self.tv or not self.art_mode_supported:
            return {"success": False, "message": "TV not connected or art mode not supported"}

        try:
            mode = "shuffle" if shuffle else "sequential"
            slideshow_type = "shuffleslideshow" if shuffle else "slideshow"

            if enabled:
                # Try auto_rotation first (works on newer 2024/2025 TVs)
                # Category 2 = "My Photos" (uploaded images), 4 = favourites, 8 = store
                try:
                    self.tv.art().set_auto_rotation_status(
                        duration=duration,
                        type=shuffle,
                        category=2
                    )
                    logger.info(f"✅ Auto-rotation enabled: {duration} min interval, {mode} mode")
                except Exception as e1:
                    logger.warning(f"set_auto_rotation_status failed: {e1}, trying set_slideshow_status...")
                    # Fallback to slideshow_status for older TVs
                    self.tv.art().set_slideshow_status(
                        duration=duration,
                        type=shuffle,
                        category=2
                    )
                    logger.info(f"✅ Slideshow enabled: {duration} min interval, {mode} mode")

                return {
                    "success": True,
                    "message": f"Slideshow enabled ({duration} min, {mode})",
                    "enabled": True,
                    "duration": duration,
                    "shuffle": shuffle
                }
            else:
                # Disable slideshow - try both methods
                try:
                    self.tv.art().set_auto_rotation_status(duration=0, category=2)
                except Exception:
                    self.tv.art().set_slideshow_status(duration=0, category=2)
                logger.info("✅ Slideshow disabled")
                return {"success": True, "message": "Slideshow disabled", "enabled": False}
        except Exception as e:
            logger.error(f"Slideshow setting failed: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return {"success": False, "message": str(e)}

    def get_slideshow_status(self) -> Dict[str, Any]:
        """Get current slideshow status"""
        if not self.connected or not self.tv or not self.art_mode_supported:
            return {"enabled": False, "message": "TV not connected"}

        try:
            status = self.tv.art().get_slideshow_status()
            logger.info(f"Slideshow status: {status}")
            return {"success": True, "status": status}
        except Exception as e:
            logger.error(f"Get slideshow status failed: {e}")
            return {"success": False, "message": str(e)}

    def change_matte(self, image_id: str, matte: str = "none") -> Dict[str, Any]:
        """Change the matte (frame/border) for an image

        Args:
            image_id: Content ID of the image
            matte: Matte type - "none" for full screen fill, or named mattes like "shadowbox_polar"
        """
        logger.info(f"Changing matte for {image_id} to: {matte}")

        if not self.connected or not self.tv or not self.art_mode_supported:
            return {"success": False, "message": "TV not connected or art mode not supported"}

        try:
            self.tv.art().change_matte(content_id=image_id, matte_id=matte)
            logger.info(f"✅ Matte changed to {matte} for {image_id}")
            return {
                "success": True,
                "message": f"Matte set to {matte}",
                "matte": matte
            }
        except Exception as e:
            logger.error(f"Change matte failed: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return {"success": False, "message": str(e)}

    def get_matte_list(self) -> Dict[str, Any]:
        """Get available matte types"""
        if not self.connected or not self.tv or not self.art_mode_supported:
            return {"success": False, "message": "TV not connected"}

        try:
            mattes = self.tv.art().get_matte_list()
            logger.info(f"Available mattes: {mattes}")
            return {"success": True, "mattes": mattes}
        except Exception as e:
            logger.error(f"Get matte list failed: {e}")
            return {"success": False, "message": str(e)}

    def select_image(self, image_id: str) -> Dict[str, Any]:
        """Select an image to display on the TV"""
        logger.info(f"Selecting image: {image_id}")

        if not self.connected or not self.tv or not self.art_mode_supported:
            return {"success": False, "message": "TV not connected or art mode not supported"}

        try:
            # Use the library's select_image method
            self.tv.art().select_image(content_id=image_id, show=True)
            logger.info(f"✅ Successfully selected image: {image_id}")
            return {"success": True, "message": f"Now displaying: {image_id}"}
        except Exception as e:
            logger.error(f"Select failed: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return {"success": False, "message": str(e)}

    def delete_image(self, image_id: str) -> Dict[str, Any]:
        """Delete an image from the TV"""
        logger.info(f"Deleting image: {image_id}")

        if not self.connected or not self.tv or not self.art_mode_supported:
            return {"success": False, "message": "TV not connected or art mode not supported"}

        try:
            self.tv.art().delete(content_id=image_id)
            logger.info(f"Successfully deleted image: {image_id}")
            return {"success": True, "message": f"Deleted image: {image_id}"}
        except Exception as e:
            logger.error(f"Delete failed: {e}")
            return {"success": False, "message": str(e)}

    def toggle_art_mode(self) -> Dict[str, Any]:
        """Toggle art mode on the TV"""
        logger.info("Toggling art mode")
        try:
            # Placeholder for toggle functionality
            return {"success": False, "message": "Toggle art mode functionality not implemented yet"}
        except Exception as e:
            logger.error(f"Toggle art mode failed: {e}")
            return {"success": False, "message": str(e)}

frame_tv_service = FrameTVService()
