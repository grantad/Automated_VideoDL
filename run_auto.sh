#!/bin/bash

# Quick run script for the automated video downloader

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "❌ Virtual environment not found. Please run ./setup.sh first"
    exit 1
fi

# Activate virtual environment
source venv/bin/activate

echo ""
echo "🤖 Starting Automated Video Downloader..."
echo ""
echo "This will download videos from ALL lessons in the course."
echo "You can customize by passing arguments:"
echo "  ./run_auto.sh 10      # Download first 10 lessons only"
echo "  ./run_auto.sh 5 11    # Download 5 lessons starting from lesson 11"
echo ""

# Run the automated downloader with any passed arguments
python auto_download_all.py "$@"

# Deactivate when done
deactivate
