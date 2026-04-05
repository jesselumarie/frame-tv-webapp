import os
import json
from typing import Dict, Any

class Config:
    def __init__(self, config_file: str = "settings.json"):
        self.config_file = config_file
        self.settings = self.load_settings()
    
    def load_settings(self) -> Dict[str, Any]:
        """Load settings from JSON file or create default settings"""
        if os.path.exists(self.config_file):
            with open(self.config_file, 'r') as f:
                return json.load(f)
        else:
            # Create default settings
            default_settings = {
                "tv": {
                    "ip_address": "192.168.1.35",
                    "port": 8002,
                    "name": "FrameTVWebApp",
                    "timeout": 10
                },
                "smartthings": {
                    "token": None,
                    "device_id": None
                },
                "upload": {
                    "max_file_size_mb": 50,
                    "allowed_formats": ["jpg", "jpeg", "png"],
                    "temp_dir": "temp_uploads"
                }
            }
            self.save_settings(default_settings)
            return default_settings
    
    def save_settings(self, settings: Dict[str, Any] = None):
        """Save settings to JSON file"""
        if settings:
            self.settings = settings
        
        with open(self.config_file, 'w') as f:
            json.dump(self.settings, f, indent=2)
    
    def get(self, key: str, default=None):
        """Get nested config value using dot notation (e.g., 'tv.ip_address')"""
        keys = key.split('.')
        value = self.settings
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        
        return value

# Global config instance
config = Config()