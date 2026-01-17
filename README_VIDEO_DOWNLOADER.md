# Video Downloader AI Agent

An intelligent agent that downloads videos from the Outskill AI Engineering Fellowship platform (or similar platforms).

## Two Modes Available

### 1. Manual Mode (Single Lesson)
Download videos from one lesson at a time - you navigate manually.

### 2. Automated Mode (All Lessons) ⭐ RECOMMENDED
Automatically finds and downloads videos from ALL lessons in the course!

## Features

- **🤖 Fully Automated**: Discovers all lessons and downloads videos automatically
- **Smart Authentication**: Opens a browser window for you to log in manually
- **Resume Support**: Can resume if interrupted - tracks which lessons are done
- **Multiple Video Detection Methods**:
  - HTML5 `<video>` elements and HLS streams (.m3u8)
  - Embedded iframes (Vimeo, YouTube, Wistia)
  - Network request interception
  - JavaScript content analysis
- **Auto-scrolling**: Automatically scrolls to load lazy-loaded content
- **Multiple Platform Support**: Handles Vimeo, YouTube, Wistia, and direct MP4/WebM files
- **HLS Support**: Uses ffmpeg to download streaming videos
- **Progress Tracking**: Shows download progress for each video
- **Organized Storage**: Creates separate folders for each lesson with proper naming

## Prerequisites

- macOS (tested on macOS 12+)
- Python 3.8 or higher
- Internet connection

## Quick Start

### Step 1: Automated Setup (Required First Time)

```bash
# Make setup script executable
chmod +x setup.sh run.sh

# Run setup (only needed once)
./setup.sh

# Run the MANUAL video downloader (single lesson)
./run.sh

# OR run the AUTOMATED downloader (all lessons) ⭐ RECOMMENDED
./run_auto.sh
```

### Step 2: Choose Your Mode

#### Option A: Automated Mode (Download ALL Lessons) ⭐ RECOMMENDED

This will automatically find all lessons and download videos from each one!

```bash
# Download ALL lessons
./run_auto.sh

# Download only first 10 lessons
./run_auto.sh 10

# Download 5 lessons starting from lesson 11
./run_auto.sh 5 11
```

**What happens:**
1. Browser opens, you log in once (2 minutes)
2. Script finds all lesson links automatically
3. Visits each lesson and downloads videos
4. Organizes videos in folders: `lesson_001_LessonName`, `lesson_002_...`
5. Saves progress - can resume if interrupted!

#### Option B: Manual Mode (Single Lesson)

Download videos from one lesson at a time:

```bash
./run.sh
```

**What happens:**
1. Browser opens
2. You have 5 minutes to log in and navigate to a lesson
3. Script detects and downloads videos from that ONE lesson
4. Repeat for each lesson manually

### Alternative: Manual Setup

```bash
# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Install Playwright browsers
playwright install chromium

# Run the downloader
python video_downloader.py
```

## How It Works

1. **Launch**: The script opens a Chromium browser window with a persistent profile
2. **First-Time Login**: On first run, log in with your Google account (devfromusc@gmail.com)
3. **Saved Session**: Your login is saved - no need to log in again on future runs!
4. **Navigate**: Navigate to the course/lesson page with videos
5. **Detection**: The agent automatically detects all videos on the page
6. **Download**: Videos are downloaded to the `downloaded_videos` folder
7. **Complete**: Browser closes when all downloads finish

**Important**: The browser profile is saved in `~/.video_downloader_profile` and persists your login between runs. After the first successful login, Google will trust this browser.

## Usage Tips

### For Platform with Authentication

1. Run the script
2. When the browser opens, log in to your account
3. Navigate to the specific lesson/module with videos
4. The agent will detect and download all videos on that page

### For Downloading Entire Course

You may need to navigate through multiple pages/lessons manually. The agent will download videos from whatever page you're currently on.

### Customizing Download Location

Edit `video_downloader.py` and change:

```python
DOWNLOAD_DIR = os.getcwd()  # Current directory
```

to:

```python
DOWNLOAD_DIR = "/path/to/your/folder"
```

### Customizing Target URL

Edit `video_downloader.py` and change:

```python
URL = "https://platform.outskill.com/c/ai-engineering-fellowship/"
```

to your desired URL.

## Supported Video Platforms

- Direct MP4/WebM files
- Vimeo (requires yt-dlp)
- YouTube (requires yt-dlp)
- Wistia (requires yt-dlp)
- HLS streams (.m3u8)
- DASH streams (.mpd)

## Troubleshooting

### No videos detected

- Make sure you're logged in
- Navigate to a specific lesson page (not just the course overview)
- Some platforms load videos only when you click on a lesson

### Download fails

- Check your internet connection
- Ensure you have sufficient disk space
- Some videos may be protected by DRM (these cannot be downloaded)

### Browser closes immediately

- Check if there are any error messages in the terminal
- Try running with: `python video_downloader.py` to see detailed logs

### Need to reset login or use different account

If you need to log in with a different account or reset your saved login:

```bash
rm -rf ~/.video_downloader_profile
```

Then run the script again and it will prompt you to log in fresh.

## Important Legal Notice

This tool is for personal educational use only. By using this tool, you agree to:

- Only download videos you have legitimate access to
- Respect the platform's Terms of Service
- Not redistribute downloaded content
- Use downloads for personal study only

## File Structure

```
.
├── video_downloader.py       # Base video downloader (single lesson)
├── auto_download_all.py      # Automated multi-lesson downloader ⭐
├── requirements.txt          # Python dependencies
├── setup.sh                  # Automated setup script
├── run.sh                    # Run single lesson downloader
├── run_auto.sh               # Run automated downloader ⭐
├── README_VIDEO_DOWNLOADER.md # This file
└── downloaded_videos/        # Created automatically
    ├── download_progress.json # Tracks completed lessons (auto mode)
    ├── lesson_001_Introduction/
    │   ├── video_1.mp4
    │   └── video_2.mp4
    ├── lesson_002_Getting_Started/
    │   └── video_1.mp4
    └── ...
```

## Advanced Configuration

The `VideoDownloaderAgent` class can be customized:

```python
agent = VideoDownloaderAgent(
    base_url="YOUR_URL",
    download_dir="/custom/path"
)
```

### Adding Custom Video Detection

Edit the `extract_video_urls()` method to add custom patterns for your platform.

### Changing Browser Settings

Edit the browser launch parameters in the `run()` method:

```python
browser = await p.chromium.launch(
    headless=False,  # Set to True for headless mode
    slow_mo=50,      # Slow down by 50ms (helpful for debugging)
)
```

## Dependencies

- `playwright`: Browser automation
- `requests`: HTTP library for downloading
- `beautifulsoup4`: HTML parsing (future enhancement)
- `yt-dlp`: YouTube/Vimeo downloading support

## Contributing

Feel free to enhance this agent! Some ideas:

- Add support for more video platforms
- Implement parallel downloads
- Add resume capability for interrupted downloads
- Create GUI interface
- Add video quality selection

## License

This tool is provided as-is for educational purposes. Use responsibly and ethically.
