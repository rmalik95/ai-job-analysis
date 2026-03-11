#!/bin/bash

# Startup script for AutoApply AI Agent (Backend + Frontend)

set -e

echo "🚀 Starting AutoApply AI Agent"
echo "==============================="
echo ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "❌ Virtual environment not found. Please run setup first:"
    echo "   python -m venv venv"
    echo "   source venv/bin/activate"
    echo "   pip install -r requirements.txt"
    exit 1
fi

# Check if frontend dependencies are installed
if [ ! -d "frontend/node_modules" ]; then
    echo "❌ Frontend dependencies not found. Installing..."
    cd frontend
    npm install
    cd ..
fi

echo "✅ Prerequisites checked"
echo ""

# Function to cleanup background processes on exit
cleanup() {
    echo ""
    echo "🛑 Shutting down servers..."
    kill $(jobs -p) 2>/dev/null
    exit 0
}

trap cleanup SIGINT SIGTERM

# Activate virtual environment
source venv/bin/activate

# Start backend in background
echo "🔧 Starting Backend API Server..."
python -m uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000 > logs/backend.log 2>&1 &
BACKEND_PID=$!
echo "   ✅ Backend started (PID: $BACKEND_PID)"
echo "   📍 API: http://localhost:8000"
echo "   📖 Docs: http://localhost:8000/docs"
echo ""

# Wait for backend to be ready
echo "⏳ Waiting for backend to be ready..."
for i in {1..30}; do
    if curl -s http://localhost:8000/health > /dev/null 2>&1; then
        echo "   ✅ Backend is ready!"
        break
    fi
    if [ $i -eq 30 ]; then
        echo "   ❌ Backend failed to start. Check logs/backend.log"
        kill $BACKEND_PID
        exit 1
    fi
    sleep 1
done
echo ""

# Start frontend in background
echo "🎨 Starting Frontend Dev Server..."
cd frontend
npm run dev > ../logs/frontend.log 2>&1 &
FRONTEND_PID=$!
cd ..
echo "   ✅ Frontend started (PID: $FRONTEND_PID)"
echo "   📍 App: http://localhost:3000"
echo ""

echo "================================"
echo "✨ All services are running!"
echo "================================"
echo ""
echo "📊 Access points:"
echo "   • Frontend:  http://localhost:3000"
echo "   • Backend:   http://localhost:8000"
echo "   • API Docs:  http://localhost:8000/docs"
echo ""
echo "📝 Logs:"
echo "   • Backend:  tail -f logs/backend.log"
echo "   • Frontend: tail -f logs/frontend.log"
echo ""
echo "Press Ctrl+C to stop all servers"
echo ""

# Keep script running and forward logs
tail -f logs/backend.log &
tail -f logs/frontend.log &

# Wait for user interrupt
wait
