import os
import logging
from typing import List, Dict, Optional, Any
import requests
import json
from config import config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SmartThingsService:
    def __init__(self):
        self.base_url = "https://api.smartthings.com/v1"
        self.device_id = None
        self.connected = False

    def get_headers(self) -> Dict[str, str]:
        """Get headers with Personal Access Token"""
        token = config.get('smartthings.token', None)
        if not token:
            raise Exception("SmartThings Personal Access Token not configured")
        
        return {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }

    def discover_frame_tv(self) -> Optional[str]:
        """Discover Samsung Frame TV in SmartThings"""
        try:
            logger.info("Discovering Samsung Frame TV via SmartThings API...")
            
            response = requests.get(
                f"{self.base_url}/devices",
                headers=self.get_headers(),
                timeout=10
            )
            response.raise_for_status()
            
            devices = response.json().get('items', [])
            logger.info(f"Found {len(devices)} devices in SmartThings")
            
            # Look for Samsung Frame TV
            for device in devices:
                device_name = device.get('name', '').lower()
                device_type = device.get('deviceTypeName', '').lower()
                manufacturer = device.get('deviceManufacturerCode', '').lower()
                
                logger.info(f"Device: {device.get('name')} | Type: {device_type} | Manufacturer: {manufacturer}")
                
                # Check if this is a Samsung TV (specifically Frame TV)
                if (('frame' in device_name or 'tv' in device_name) and 
                    ('samsung' in manufacturer or 'samsung' in device_type)):
                    
                    logger.info(f"Found Samsung Frame TV: {device.get('name')} (ID: {device.get('deviceId')})")
                    return device.get('deviceId')
            
            logger.warning("No Samsung Frame TV found in SmartThings")
            return None
            
        except Exception as e:
            logger.error(f"Failed to discover Frame TV: {e}")
            return None

    def connect(self) -> bool:
        """Connect to Samsung Frame TV via SmartThings"""
        try:
            # Check if device ID is already configured
            self.device_id = config.get('smartthings.device_id', None)
            
            if not self.device_id:
                # Discover the Frame TV
                self.device_id = self.discover_frame_tv()
                if not self.device_id:
                    return False
                
                # Save device ID to config
                current_settings = config.settings.copy()
                if 'smartthings' not in current_settings:
                    current_settings['smartthings'] = {}
                current_settings['smartthings']['device_id'] = self.device_id
                config.save_settings(current_settings)
                logger.info(f"Saved Frame TV device ID: {self.device_id}")
            
            # Test connection by getting device status
            response = requests.get(
                f"{self.base_url}/devices/{self.device_id}/status",
                headers=self.get_headers(),
                timeout=10
            )
            response.raise_for_status()
            
            status = response.json()
            logger.info(f"Connected to Frame TV via SmartThings: {status}")
            self.connected = True
            return True
            
        except Exception as e:
            logger.error(f"SmartThings connection failed: {e}")
            self.connected = False
            return False

    def get_status(self) -> Dict[str, Any]:
        """Get TV status via SmartThings API"""
        if not self.connected or not self.device_id:
            return {
                "connected": False,
                "power": "unknown",
                "volume": 0,
                "muted": False
            }
        
        try:
            response = requests.get(
                f"{self.base_url}/devices/{self.device_id}/status",
                headers=self.get_headers(),
                timeout=10
            )
            response.raise_for_status()
            
            status = response.json()
            components = status.get('components', {})
            main_component = components.get('main', {})
            
            # Extract relevant status information
            switch_status = main_component.get('switch', {})
            audio_volume = main_component.get('audioVolume', {})
            audio_mute = main_component.get('audioMute', {})
            
            return {
                "connected": True,
                "power": switch_status.get('switch', {}).get('value', 'unknown'),
                "volume": audio_volume.get('volume', {}).get('value', 0),
                "muted": audio_mute.get('mute', {}).get('value', 'unmuted') == 'muted'
            }
            
        except Exception as e:
            logger.error(f"Failed to get SmartThings status: {e}")
            return {
                "connected": False,
                "power": "unknown",
                "volume": 0,
                "muted": False
            }

    def power_on(self) -> bool:
        """Turn TV on via SmartThings"""
        return self._send_command("switch", "on")

    def power_off(self) -> bool:
        """Turn TV off via SmartThings"""
        return self._send_command("switch", "off")

    def set_volume(self, volume: int) -> bool:
        """Set TV volume via SmartThings"""
        return self._send_command("audioVolume", "setVolume", {"volume": volume})

    def mute(self) -> bool:
        """Mute TV via SmartThings"""
        return self._send_command("audioMute", "mute")

    def unmute(self) -> bool:
        """Unmute TV via SmartThings"""
        return self._send_command("audioMute", "unmute")

    def _send_command(self, capability: str, command: str, arguments: Optional[Dict] = None) -> bool:
        """Send command to TV via SmartThings API"""
        if not self.connected or not self.device_id:
            logger.error("Not connected to SmartThings")
            return False
        
        try:
            payload = {
                "commands": [
                    {
                        "component": "main",
                        "capability": capability,
                        "command": command
                    }
                ]
            }
            
            if arguments:
                payload["commands"][0]["arguments"] = [arguments]
            
            logger.info(f"Sending SmartThings command: {capability}.{command} with args: {arguments}")
            
            response = requests.post(
                f"{self.base_url}/devices/{self.device_id}/commands",
                headers=self.get_headers(),
                json=payload,
                timeout=10
            )
            response.raise_for_status()
            
            logger.info(f"SmartThings command sent successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send SmartThings command: {e}")
            return False

    def disconnect(self):
        """Disconnect from SmartThings"""
        self.connected = False
        self.device_id = None

# Global service instance
smartthings_service = SmartThingsService()