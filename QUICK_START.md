# Quick Start Guide - Video Downloader

## First Time Setup (5 minutes)

```bash
# 1. Run setup
./setup.sh

# Wait for installation to complete...
```

## Download ALL Videos (Recommended) ⭐

```bash
# Download all lessons automatically
./run_auto.sh
```

**That's it!** The script will:
1. Ask you to log in (2 minutes)
2. Find all lessons automatically
3. Download videos from each lesson
4. Save them in organized folders

### Advanced Usage

```bash
# Download only first 10 lessons
./run_auto.sh 10

# Download lessons 11-20 (10 lessons starting from #11)
./run_auto.sh 10 11

# Resume after interruption (just run again)
./run_auto.sh
```

## Download Single Lesson (Manual)

```bash
./run.sh
```

Then navigate to the lesson page within 5 minutes.

## File Organization

Videos are saved in:
```
downloaded_videos/
├── lesson_001_Introduction/
│   └── video_1.mp4
├── lesson_002_Getting_Started/
│   └── video_1.mp4
└── ...
```

## Troubleshooting

### "No videos found"
- Make sure you're logged in
- Check that you're on a lesson page (not course overview)
- Some lessons may not have videos

### "Error downloading"
- Check your internet connection
- The video may be DRM protected (can't download)
- Try running the lesson again

### Resume interrupted download
Just run `./run_auto.sh` again - it tracks progress!

### Reset login
```bash
rm -rf ~/.video_downloader_profile
```

## Need Help?

Check the full README: `README_VIDEO_DOWNLOADER.md`
