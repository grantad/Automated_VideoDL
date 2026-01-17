#!/bin/bash

echo "🚀 Setting up Video Downloader AI Agent..."
echo ""

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed. Please install Python 3 first."
    exit 1
fi

echo "✅ Python 3 found"

# Create virtual environment
echo "📦 Creating virtual environment..."
python3 -m venv venv

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source venv/bin/activate

# Install requirements
echo "📥 Installing Python packages..."
pip install --upgrade pip
pip install -r requirements.txt

# Install Playwright browsers
echo "🌐 Installing Playwright browsers (this may take a few minutes)..."
playwright install chromium

echo ""
echo "✅ Setup complete!"
echo ""
echo "To run the video downloader:"
echo "  1. Activate the virtual environment: source venv/bin/activate"
echo "  2. Run the script: python video_downloader.py"
echo ""
echo "Or use the quick run script: ./run.sh"
