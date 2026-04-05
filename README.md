# Samsung Frame TV Web Controller

A comprehensive TypeScript web application for controlling and managing your Samsung Frame TV's art mode features. This project includes a React/Vite frontend and a Python FastAPI backend that uses the `samsung-tv-ws-api` library to provide full Frame TV functionality.

## Features

- ✅ **Connect to Samsung Frame TV** - Automatic connection with pairing support
- ✅ **Art Mode Control** - Toggle art mode on/off
- ✅ **Image Management** - Upload, view, select, and delete images
- ✅ **Image Upload** - Upload JPG/PNG images with automatic resizing
- ✅ **Image Gallery** - Browse your TV's art collection with thumbnails
- ✅ **Real-time Status** - View current TV connection and art mode status
- ✅ **Settings Management** - Configure TV IP address and credentials
- ✅ **Process Management** - PM2 support for production deployment

## Architecture

- **Frontend**: React + TypeScript + Vite
- **Backend**: Python + FastAPI + samsung-tv-ws-api
- **Process Management**: PM2
- **Image Processing**: Pillow (PIL)

## Requirements

- Samsung Frame TV (2016+) with network connection
- Node.js 16+
- Python 3.8+
- PM2 (for production)

## Installation

### 1. Clone and Setup Project

```bash
git clone <repository-url>
cd frame-tv-webapp
```

### 2. Frontend Setup

```bash
# Install frontend dependencies
npm install

# Build frontend
npm run build
```

### 3. Backend Setup

```bash
# Navigate to backend directory
cd backend

# Create Python virtual environment
python3 -m venv frametv
source frametv/bin/activate  # On Windows: venv\\Scripts\\activate

# Install Python dependencies
pip install -r requirements.txt
```

### 4. TV Configuration

Update the backend settings by editing `backend/settings.json` (auto-created on first run):

```json
{
  "tv": {
    "ip_address": "192.168.1.35",  // Your TV's IP address
    "port": 8002,
    "name": "FrameTVWebApp",
    "timeout": 10
  },
  "upload": {
    "max_file_size_mb": 50,
    "allowed_formats": ["jpg", "jpeg", "png"],
    "temp_dir": "temp_uploads"
  }
}
```

## Usage

### Development Mode

**Terminal 1 - Backend:**
```bash
cd backend
source venv/bin/activate
python main.py
```

**Terminal 2 - Frontend:**
```bash
npm run dev
```

Open http://localhost:5173 in your browser.

### Production Mode with PM2

```bash
# Install PM2 globally
npm install -g pm2

# Start backend with PM2
cd backend
pm2 start ecosystem.config.js

# Build and serve frontend
npm run build
npm run preview  # or use a proper web server like nginx

# PM2 Management Commands
pm2 status           # Check status
pm2 logs            # View logs
pm2 restart frame-tv-backend
pm2 stop frame-tv-backend
pm2 delete frame-tv-backend
```

## API Endpoints

The backend API runs on http://localhost:8000 with the following endpoints:

### TV Control
- `POST /tv/connect` - Connect to Frame TV
- `POST /tv/disconnect` - Disconnect from TV
- `GET /tv/status` - Get connection and art mode status
- `POST /tv/art-mode/toggle` - Toggle art mode on/off

### Art Management
- `GET /art/images` - List all art images on TV
- `POST /art/upload` - Upload new image to TV
- `POST /art/select/{image_id}` - Select/display specific image
- `DELETE /art/delete/{image_id}` - Delete image from TV

### Settings
- `GET /settings` - Get current settings
- `PUT /settings` - Update settings

## Troubleshooting

### Connection Issues

1. **TV Not Found**: Ensure your TV and computer are on the same network
2. **Connection Refused**: Make sure your TV is powered on and network-connected
3. **Pairing Required**: When connecting for the first time, accept the connection on your TV screen
4. **Auth Issues**: Try generating new credentials in Settings or clearing stored tokens

### Common Problems

**"Art mode not supported"**
- Ensure you have a Samsung Frame TV (2016+)
- Verify the TV model supports art mode

**"Upload failed"**
- Check file format (JPG/PNG only)
- Verify file size is under 50MB
- Ensure stable network connection

**Backend won't start**
- Check if port 8000 is already in use
- Verify Python virtual environment is activated
- Check all dependencies are installed

### Network Configuration

If your TV is on a different IP address:

1. Find your TV's IP address in TV Settings > Network
2. Update the IP in the web app Settings
3. Reconnect to apply changes

## Development

### Project Structure

```
frame-tv-webapp/
├── backend/                 # Python FastAPI backend
│   ├── main.py             # FastAPI application
│   ├── frame_tv_service.py # Samsung TV API wrapper
│   ├── config.py           # Configuration management
│   ├── requirements.txt    # Python dependencies
│   └── ecosystem.config.js # PM2 configuration
├── src/                    # React frontend source
│   ├── components/         # React components
│   ├── services/          # API services
│   └── types/             # TypeScript type definitions
├── package.json           # Frontend dependencies
└── vite.config.ts        # Vite configuration
```

### Adding New Features

1. **Backend**: Add new endpoints in `main.py`
2. **TV Integration**: Extend `frame_tv_service.py`
3. **Frontend**: Add components in `src/components/`
4. **API Integration**: Update `src/services/frameTV.ts`

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is open source. Feel free to use and modify as needed.

## Acknowledgments

- [samsung-tv-ws-api](https://github.com/xchwarze/samsung-tv-ws-api) - Python library for Samsung TV integration
- Samsung Frame TV community for protocol documentation
