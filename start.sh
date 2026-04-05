#!/bin/bash

# Frame TV Web Controller Start Script

echo "🖼️  Starting Frame TV Web Controller..."

# Check if PM2 is installed
if ! command -v pm2 &> /dev/null; then
    echo "⚠️  PM2 not found. Installing PM2..."
    npm install -g pm2
fi

# Check if Python virtual environment exists
if [ ! -d "backend/venv" ]; then
    echo "⚠️  Python virtual environment not found. Creating..."
    cd backend
    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt
    cd ..
fi

# Start backend with PM2
echo "🔧 Starting Python backend..."
cd backend
pm2 start ecosystem.config.js
cd ..

# Start frontend development server
echo "⚡ Starting frontend development server..."
npm run dev &
FRONTEND_PID=$!

echo ""
echo "🎉 Frame TV Controller is starting up!"
echo ""
echo "📱 Frontend: http://localhost:5173"
echo "🔌 Backend API: http://localhost:8000"
echo "📊 PM2 Dashboard: pm2 monit"
echo ""
echo "💡 To stop:"
echo "   Frontend: Press Ctrl+C in this terminal"
echo "   Backend: pm2 stop frame-tv-backend"
echo ""

# Wait for frontend to exit
wait $FRONTEND_PID