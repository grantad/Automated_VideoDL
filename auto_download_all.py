#!/usr/bin/env python3
"""
Automated AI Agent for downloading ALL videos from Outskill course
This script will automatically:
1. Find all lesson links on the course page
2. Visit each lesson
3. Download videos from each lesson
4. Organize them by lesson name
"""

import asyncio
import os
import re
import json
from pathlib import Path
from playwright.async_api import async_playwright
import requests
from urllib.parse import urljoin, urlparse
import time
from video_downloader import VideoDownloaderAgent

class AutoVideoDownloader(VideoDownloaderAgent):
    """Extended downloader that automatically finds and downloads from all lessons"""

    def __init__(self, base_url, download_dir=None):
        super().__init__(base_url, download_dir)
        self.lesson_links = []
        self.downloaded_lessons = set()
        self.progress_file = self.download_dir / "download_progress.json"
        self.load_progress()

    def load_progress(self):
        """Load previously downloaded lessons to resume if interrupted"""
        if self.progress_file.exists():
            try:
                with open(self.progress_file, 'r') as f:
                    data = json.load(f)
                    self.downloaded_lessons = set(data.get('downloaded', []))
                print(f"📋 Loaded progress: {len(self.downloaded_lessons)} lessons already downloaded")
            except Exception:
                pass

    def save_progress(self, lesson_url):
        """Save progress after each lesson"""
        self.downloaded_lessons.add(lesson_url)
        try:
            with open(self.progress_file, 'w') as f:
                json.dump({'downloaded': list(self.downloaded_lessons)}, f, indent=2)
        except Exception as e:
            print(f"⚠️  Could not save progress: {e}")

    async def find_lesson_links(self, page):
        """Find all lesson/module links on the course page"""
        print("\n🔍 Searching for lesson links on the course page...")

        try:
            # Wait for page to load with longer timeout
            print("   ⏳ Waiting for page to load...")
            try:
                await page.wait_for_load_state('networkidle', timeout=30000)
            except Exception:
                print("   ⚠️  Page still loading, continuing anyway...")

            await asyncio.sleep(5)

            # Scroll to load any lazy content
            print("   📜 Scrolling to load all content...")
            try:
                await page.evaluate("""
                    window.scrollTo(0, document.body.scrollHeight);
                """)
                await asyncio.sleep(3)
                await page.evaluate("""
                    window.scrollTo(0, 0);
                """)
                await asyncio.sleep(2)
            except Exception:
                pass

            # Get all links on the page
            all_links = await page.query_selector_all('a')
            print(f"   Found {len(all_links)} total links on page")

            lesson_links = []
            seen_urls = set()

            # Try multiple patterns to find lesson links
            patterns = ['/posts/', '/lessons/', '/modules/', '/videos/', '/content/']

            for link in all_links:
                try:
                    href = await link.get_attribute('href')
                    text = await link.inner_text()

                    if not href:
                        continue

                    # Make absolute URL
                    if not href.startswith('http'):
                        href = urljoin(self.base_url, href)

                    # Filter for lesson/post/content URLs using multiple patterns
                    is_lesson = any(pattern in href for pattern in patterns)

                    # Also exclude non-lesson links
                    is_not_lesson = any(x in href.lower() for x in ['/members/', '/settings/', '/profile/', '/search'])

                    if is_lesson and not is_not_lesson and href not in seen_urls:
                        lesson_links.append({
                            'url': href,
                            'title': text.strip() if text else 'Untitled'
                        })
                        seen_urls.add(href)

                except Exception:
                    continue

            print(f"\n✅ Found {len(lesson_links)} potential lesson links")

            # Show first few lessons
            if lesson_links:
                print("\n📚 First 10 lessons found:")
                for i, lesson in enumerate(lesson_links[:10], 1):
                    title = lesson['title'][:60] + '...' if len(lesson['title']) > 60 else lesson['title']
                    print(f"   {i}. {title}")

                if len(lesson_links) > 10:
                    print(f"   ... and {len(lesson_links) - 10} more")
            else:
                # Debug: show current URL
                current_url = page.url
                print(f"\n⚠️  No lesson links found!")
                print(f"   Current URL: {current_url}")
                print(f"   Tip: Make sure you're on the main course page, not a specific lesson.")

            return lesson_links

        except Exception as e:
            print(f"❌ Error finding lessons: {e}")
            import traceback
            traceback.print_exc()
            return []

    async def download_lesson_videos(self, page, lesson_info, lesson_num):
        """Download videos from a specific lesson"""
        lesson_url = lesson_info['url']
        lesson_title = lesson_info['title']

        # Clean title for folder name
        safe_title = re.sub(r'[<>:"/\\|?*]', '_', lesson_title)
        safe_title = safe_title[:50]  # Limit length

        print(f"\n{'='*70}")
        print(f"📖 Lesson {lesson_num}: {lesson_title}")
        print(f"🔗 URL: {lesson_url}")
        print(f"{'='*70}")

        # Create lesson folder
        lesson_dir = self.download_dir / f"lesson_{lesson_num:03d}_{safe_title}"
        lesson_dir.mkdir(exist_ok=True)

        # Temporarily change download dir for this lesson
        original_dir = self.download_dir
        self.download_dir = lesson_dir

        try:
            # Navigate to lesson
            print(f"🌐 Navigating to lesson...")
            await page.goto(lesson_url, wait_until='domcontentloaded', timeout=30000)
            await asyncio.sleep(5)  # Wait for videos to load

            # Extract videos
            videos = await self.extract_video_urls(page)

            if not videos:
                print("⚠️  No videos found on this lesson page")
                return 0

            # Get cookies for authenticated downloads
            context = page.context
            cookies = await context.cookies()

            # Download all videos
            download_count = 0
            for i, video in enumerate(videos):
                await self.download_video(video, i, cookies)
                # Check if file was actually created
                expected_file = lesson_dir / f"video_{i + 1}.mp4"
                if expected_file.exists():
                    download_count += 1

            print(f"\n✅ Downloaded {download_count} video(s) from this lesson")
            return download_count

        except Exception as e:
            print(f"❌ Error downloading from lesson: {e}")
            return 0
        finally:
            # Restore original download dir
            self.download_dir = original_dir

    async def run_auto(self, max_lessons=None, start_from=1):
        """
        Automatically download videos from all lessons

        Args:
            max_lessons: Maximum number of lessons to download (None = all)
            start_from: Start from this lesson number (1-indexed)
        """
        print("🤖 Automated Video Downloader Starting...")
        print(f"📂 Download directory: {self.download_dir}")
        print(f"🌐 Target URL: {self.base_url}")
        if max_lessons:
            print(f"🎯 Will download up to {max_lessons} lessons")
        if start_from > 1:
            print(f"▶️  Starting from lesson {start_from}")
        print()

        async with async_playwright() as p:
            # Use persistent browser context
            user_data_dir = os.path.expanduser("~/.video_downloader_profile")
            os.makedirs(user_data_dir, exist_ok=True)

            print(f"🔐 Using persistent login (saved browser session)...")
            if not os.path.exists(os.path.join(user_data_dir, "Default")):
                print(f"   📝 First time setup: Please log in with your Google account")
                print(f"   💾 Your login will be saved for future runs")
            else:
                print(f"   ✅ Using saved login session")
            print()

            context = await p.chromium.launch_persistent_context(
                user_data_dir,
                headless=False,
                viewport={'width': 1920, 'height': 1080},
                args=[
                    '--disable-blink-features=AutomationControlled',
                    '--disable-dev-shm-usage',
                ]
            )
            page = context.pages[0] if context.pages else await context.new_page()

            # Navigate to course page
            print(f"🌐 Navigating to course page...")
            await page.goto(self.base_url, wait_until='domcontentloaded')

            # Give user time to log in if needed
            print("\n🔐 Please ensure you're logged in...")
            print("⏳ You have 2 MINUTES to log in if needed")
            print("   (If already logged in, the script will continue automatically)\n")

            for remaining in range(120, 0, -30):
                mins, secs = divmod(remaining, 60)
                print(f"   ⏰ Time remaining: {mins}:{secs:02d}")
                await asyncio.sleep(30)

            print("\n✅ Proceeding to find lessons...\n")

            # Find all lesson links
            self.lesson_links = await self.find_lesson_links(page)

            if not self.lesson_links:
                print("\n❌ No lessons found. Make sure you're on the correct course page.")
                await context.close()
                return

            # Filter lessons based on start_from and max_lessons
            lessons_to_download = self.lesson_links[start_from - 1:]
            if max_lessons:
                lessons_to_download = lessons_to_download[:max_lessons]

            total_videos = 0
            successful_lessons = 0

            print(f"\n{'='*70}")
            print(f"🚀 Starting download of {len(lessons_to_download)} lessons")
            print(f"{'='*70}\n")

            # Download from each lesson
            for idx, lesson_info in enumerate(lessons_to_download, start=start_from):
                # Skip if already downloaded
                if lesson_info['url'] in self.downloaded_lessons:
                    print(f"\n⏭️  Skipping lesson {idx} (already downloaded)")
                    continue

                try:
                    video_count = await self.download_lesson_videos(page, lesson_info, idx)
                    total_videos += video_count

                    if video_count > 0:
                        successful_lessons += 1
                        self.save_progress(lesson_info['url'])

                    # Small delay between lessons
                    if idx < len(lessons_to_download):
                        print(f"\n⏸️  Waiting 3 seconds before next lesson...")
                        await asyncio.sleep(3)

                except Exception as e:
                    print(f"\n❌ Failed to download lesson {idx}: {e}")
                    print(f"   Continuing to next lesson...")
                    continue

            # Final summary
            print(f"\n{'='*70}")
            print(f"🎉 DOWNLOAD COMPLETE!")
            print(f"{'='*70}")
            print(f"✅ Successfully downloaded from {successful_lessons} lessons")
            print(f"📹 Total videos downloaded: {total_videos}")
            print(f"📂 Videos saved to: {self.download_dir}")
            print(f"{'='*70}\n")

            # Close browser
            await context.close()


async def main():
    """Entry point"""
    import sys

    # Configuration
    URL = "https://platform.outskill.com/c/ai-engineering-fellowship/"
    DOWNLOAD_DIR = os.getcwd()  # Current directory

    # Parse command line arguments
    max_lessons = None
    start_from = 1

    if len(sys.argv) > 1:
        try:
            max_lessons = int(sys.argv[1])
            print(f"📊 Will download maximum {max_lessons} lessons")
        except ValueError:
            pass

    if len(sys.argv) > 2:
        try:
            start_from = int(sys.argv[2])
            print(f"▶️  Starting from lesson {start_from}")
        except ValueError:
            pass

    # Create and run automated agent
    agent = AutoVideoDownloader(URL, DOWNLOAD_DIR)
    await agent.run_auto(max_lessons=max_lessons, start_from=start_from)


if __name__ == "__main__":
    print("""
╔══════════════════════════════════════════════════════════════╗
║      Automated Video Downloader AI Agent                    ║
║                                                              ║
║  This will automatically download videos from ALL lessons   ║
║  in the course. You can stop it anytime with Ctrl+C.        ║
║                                                              ║
║  Usage:                                                      ║
║    python auto_download_all.py [max_lessons] [start_from]   ║
║                                                              ║
║  Examples:                                                   ║
║    python auto_download_all.py          # Download all      ║
║    python auto_download_all.py 10       # Download first 10 ║
║    python auto_download_all.py 5 11     # Download 5 from #11║
║                                                              ║
║  ⚠️  IMPORTANT NOTICE:                                        ║
║  • Only download videos you have legitimate access to       ║
║  • Respect the platform's Terms of Service                  ║
║  • This is for personal educational use only                ║
║  • Do not redistribute downloaded content                   ║
╚══════════════════════════════════════════════════════════════╝
    """)

    asyncio.run(main())
