#!/bin/bash

# AutoApply AI Agent - Quick Setup Script
# This script helps you set up the project quickly

set -e  # Exit on error

echo "🤖 AutoApply AI Agent - Setup Script"
echo "===================================="
echo ""

# Check Python version
echo "📋 Checking Python version..."
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo "   Python version: $python_version"

if ! python3 -c 'import sys; assert sys.version_info >= (3, 11)' 2>/dev/null; then
    echo "   ❌ Error: Python 3.11+ required"
    exit 1
fi
echo "   ✅ Python version OK"
echo ""

# Create virtual environment
echo "🔧 Creating virtual environment..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo "   ✅ Virtual environment created"
else
    echo "   ℹ️  Virtual environment already exists"
fi
echo ""

# Activate virtual environment
echo "🔌 Activating virtual environment..."
source venv/bin/activate
echo "   ✅ Virtual environment activated"
echo ""

# Install dependencies
echo "📦 Installing dependencies..."
pip install --upgrade pip > /dev/null
pip install -r requirements.txt
echo "   ✅ Dependencies installed"
echo ""

# Install Playwright browsers
echo "🌐 Installing Playwright browsers..."
playwright install chromium
echo "   ✅ Playwright browsers installed"
echo ""

# Create .env file if it doesn't exist
if [ ! -f ".env" ]; then
    echo "⚙️  Creating .env file from template..."
    cp .env.example .env
    echo "   ✅ .env file created"
    echo "   ⚠️  IMPORTANT: Edit .env and add your API keys!"
else
    echo "   ℹ️  .env file already exists"
fi
echo ""

# Create necessary directories
echo "📁 Creating runtime directories..."
mkdir -p data logs output
echo "   ✅ Directories created"
echo ""

echo "✨ Setup complete!"
echo ""
echo "📝 Next steps:"
echo "   1. Edit .env and add your API keys:"
echo "      - OPENAI_API_KEY"
echo "      - SENDER_EMAIL and EMAIL_PASSWORD"
echo "      - CV_PATH"
echo ""
echo "   2. Review config/scraper_config.yaml"
echo ""
echo "   3. Run the agent:"
echo "      python -m src.main"
echo ""
echo "   4. Run tests:"
echo "      pytest"
echo ""
echo "Happy job hunting! 🎯"
