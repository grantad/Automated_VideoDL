#!/bin/bash

# Quick run script for the video downloader

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "❌ Virtual environment not found. Please run ./setup.sh first"
    exit 1
fi

# Activate virtual environment
source venv/bin/activate

# Run the video downloader
python video_downloader.py

# Deactivate when done
deactivate
