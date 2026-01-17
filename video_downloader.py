#!/usr/bin/env python3
"""
AI Agent for downloading videos from Outskill platform
Requires: playwright, requests, beautifulsoup4
Install: pip install playwright requests beautifulsoup4 && playwright install chromium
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

class VideoDownloaderAgent:
    def __init__(self, base_url, download_dir=None):
        self.base_url = base_url
        self.download_dir = Path(download_dir or os.getcwd()) / "downloaded_videos"
        self.download_dir.mkdir(exist_ok=True)
        self.videos_found = []
        self.session_cookies = None

    async def authenticate(self, page):
        """
        Handle authentication - user will need to log in manually
        """
        print("🔐 Please log in to the platform in the browser window...")
        print("⏳ Take your time to:")
        print("   1. Log in with your Google account (devfromusc@gmail.com)")
        print("   2. Navigate to a specific LESSON page with a video")
        print("   3. Wait for the video player to load on the page")
        print("   ")
        print("   ⏱️  You have 5 MINUTES to log in and navigate to a video\n")

        # Give user 5 minutes to log in and navigate with countdown
        for remaining in range(300, 0, -30):
            mins, secs = divmod(remaining, 60)
            print(f"   ⏰ Time remaining: {mins}:{secs:02d}")
            await asyncio.sleep(30)

        print("\n✅ Proceeding to detect videos...")

    async def extract_video_urls(self, page):
        """
        Extract video URLs from the page
        """
        print("\n🔍 Searching for videos on the page...")

        try:
            # Wait for page to fully load
            await page.wait_for_load_state('networkidle', timeout=10000)
            await asyncio.sleep(3)  # Additional wait for dynamic content
        except Exception:
            # Page may be navigating, wait a bit
            await asyncio.sleep(2)

        videos = []

        try:
            # Method 1: Look for HTML5 video elements
            video_elements = await page.query_selector_all('video')
            print(f"   Found {len(video_elements)} <video> elements")

            for video in video_elements:
                try:
                    src = await video.get_attribute('src')
                    if src:
                        videos.append({'url': src, 'type': 'html5'})

                    # Check source elements within video
                    sources = await video.query_selector_all('source')
                    for source in sources:
                        src = await source.get_attribute('src')
                        if src:
                            videos.append({'url': src, 'type': 'html5'})
                except Exception:
                    continue

            # Method 2: Look for iframes (Vimeo, YouTube, etc.)
            iframes = await page.query_selector_all('iframe')
            print(f"   Found {len(iframes)} iframe elements")

            for iframe in iframes:
                try:
                    src = await iframe.get_attribute('src')
                    if src and ('vimeo.com' in src or 'youtube.com' in src or 'wistia' in src):
                        # Filter out non-video URLs (like Google login checks)
                        if self._is_valid_video_url(src):
                            videos.append({'url': src, 'type': 'iframe', 'platform': self._detect_platform(src)})
                except Exception:
                    continue

            # Method 3: Intercept network requests for video files
            print("   Monitoring network requests for video files...")

            # Scroll through the page to trigger lazy loading
            await self._scroll_page(page)

            # Method 4: Check page content for video URLs in JavaScript
            content = await page.content()

            # Look for common video patterns
            patterns = [
                r'https?://[^\s"\']+\.(?:mp4|webm|m3u8|mpd)',
                r'https?://player\.vimeo\.com/video/\d+',
                r'https?://(?:www\.)?youtube\.com/embed/[\w-]+',
                r'https?://fast\.wistia\.net/embed/iframe/\w+',
            ]

            for pattern in patterns:
                matches = re.findall(pattern, content)
                for match in matches:
                    if not any(v['url'] == match for v in videos):
                        videos.append({'url': match, 'type': 'extracted'})

        except Exception as e:
            print(f"   ⚠️  Error during video detection: {str(e)[:100]}")
            print(f"   Continuing anyway...")

        print(f"\n✅ Total videos found: {len(videos)}")
        return videos

    async def _scroll_page(self, page):
        """Scroll through the page to load lazy content"""
        print("   Scrolling to load lazy content...")
        try:
            await page.evaluate("""
                async () => {
                    await new Promise((resolve) => {
                        let totalHeight = 0;
                        const distance = 100;
                        const timer = setInterval(() => {
                            const scrollHeight = document.body.scrollHeight;
                            window.scrollBy(0, distance);
                            totalHeight += distance;

                            if(totalHeight >= scrollHeight){
                                clearInterval(timer);
                                resolve();
                            }
                        }, 100);
                    });
                }
            """)
            await asyncio.sleep(2)
        except Exception as e:
            # Ignore errors during scrolling (e.g., page navigation)
            print(f"   (Scroll interrupted - likely due to page navigation)")

    def _is_valid_video_url(self, url):
        """Check if URL is actually a video (not login, tracking, etc.)"""
        # Exclude common non-video patterns
        exclude_patterns = [
            'CheckConnection',
            'accounts.google.com',
            'accounts.youtube.com',
            '/auth/',
            '/login',
            '/signin',
            'analytics',
            'tracking',
        ]

        for pattern in exclude_patterns:
            if pattern in url:
                return False

        # Must contain actual video indicators
        video_indicators = [
            '/embed/',
            '/video/',
            '/watch',
            'player.',
            '.mp4',
            '.webm',
            '.m3u8',
            'wistia.net/embed',
        ]

        return any(indicator in url for indicator in video_indicators)

    def _detect_platform(self, url):
        """Detect video hosting platform"""
        if 'vimeo.com' in url:
            return 'vimeo'
        elif 'youtube.com' in url or 'youtu.be' in url:
            return 'youtube'
        elif 'wistia' in url:
            return 'wistia'
        return 'unknown'

    async def download_video(self, video_info, index, cookies=None):
        """Download a video file"""
        url = video_info['url']
        video_type = video_info.get('type', 'unknown')
        platform = video_info.get('platform', 'unknown')

        print(f"\n📥 Downloading video {index + 1}: {url[:80]}...")
        print(f"   Type: {video_type}, Platform: {platform}")

        # Skip blob URLs (can't download)
        if url.startswith('blob:'):
            print(f"   ⚠️  Skipping blob URL (not downloadable)")
            return

        # Handle different video types
        if platform == 'vimeo':
            await self._download_vimeo(url, index, cookies)
        elif platform == 'youtube':
            await self._download_youtube(url, index)
        elif platform == 'wistia':
            await self._download_wistia(url, index, cookies)
        elif '.m3u8' in url or 'hls' in url.lower():
            # HLS stream - use ffmpeg or yt-dlp
            await self._download_hls(url, index, cookies)
        else:
            # Direct download for MP4, WebM, etc.
            await self._download_direct(url, index, cookies)

    async def _download_direct(self, url, index, cookies=None):
        """Download video file directly"""
        try:
            # Make absolute URL
            if not url.startswith('http'):
                url = urljoin(self.base_url, url)

            # Prepare headers
            headers = {
                'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
            }

            # Add cookies if available
            session = requests.Session()
            if cookies:
                for cookie in cookies:
                    session.cookies.set(cookie['name'], cookie['value'])

            # Download
            response = session.get(url, headers=headers, stream=True)
            response.raise_for_status()

            # Determine filename
            filename = self._get_filename(url, index, response)
            filepath = self.download_dir / filename

            # Save file
            total_size = int(response.headers.get('content-length', 0))
            downloaded = 0

            with open(filepath, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)
                        if total_size > 0:
                            progress = (downloaded / total_size) * 100
                            print(f"\r   Progress: {progress:.1f}%", end='')

            print(f"\n✅ Saved: {filepath}")

        except Exception as e:
            print(f"❌ Error downloading: {e}")

    async def _download_vimeo(self, url, index, cookies):
        """Download Vimeo video using yt-dlp if available"""
        print("   ℹ️  Vimeo video detected. Using yt-dlp for download...")
        print("   💡 If yt-dlp is not installed: pip install yt-dlp")

        try:
            import subprocess
            filename = f"video_{index + 1}_vimeo.mp4"
            filepath = self.download_dir / filename

            cmd = ['yt-dlp', '-o', str(filepath), url]
            subprocess.run(cmd, check=True)
            print(f"✅ Saved: {filepath}")
        except ImportError:
            print("❌ yt-dlp not found. Install it with: pip install yt-dlp")
        except Exception as e:
            print(f"❌ Error: {e}")

    async def _download_youtube(self, url, index):
        """Download YouTube video using yt-dlp"""
        print("   ℹ️  YouTube video detected. Using yt-dlp for download...")
        print("   💡 If yt-dlp is not installed: pip install yt-dlp")

        try:
            import subprocess
            filename = f"video_{index + 1}_youtube.mp4"
            filepath = self.download_dir / filename

            cmd = ['yt-dlp', '-o', str(filepath), url]
            subprocess.run(cmd, check=True)
            print(f"✅ Saved: {filepath}")
        except ImportError:
            print("❌ yt-dlp not found. Install it with: pip install yt-dlp")
        except Exception as e:
            print(f"❌ Error: {e}")

    async def _download_wistia(self, url, index, cookies):
        """Download Wistia video"""
        # Similar to Vimeo, can use yt-dlp
        await self._download_vimeo(url, index, cookies)

    async def _download_hls(self, url, index, cookies):
        """Download HLS stream (.m3u8) using ffmpeg or yt-dlp"""
        print("   ℹ️  HLS stream detected (.m3u8). Using ffmpeg for download...")

        # Try ffmpeg first (better for HLS), then fall back to yt-dlp
        try:
            import subprocess
            filename = f"video_{index + 1}.mp4"
            filepath = self.download_dir / filename

            # Check if ffmpeg is available
            try:
                subprocess.run(['ffmpeg', '-version'], capture_output=True, check=True)
                use_ffmpeg = True
            except (FileNotFoundError, subprocess.CalledProcessError):
                use_ffmpeg = False

            if use_ffmpeg:
                print("   🎬 Using ffmpeg to download HLS stream...")
                # Add headers if cookies are available
                headers = ""
                if cookies:
                    cookie_str = "; ".join([f"{c['name']}={c['value']}" for c in cookies])
                    headers = f"Cookie: {cookie_str}"

                cmd = ['ffmpeg', '-i', url, '-c', 'copy', '-bsf:a', 'aac_adtstoasc', str(filepath)]
                if headers:
                    cmd = ['ffmpeg', '-headers', headers, '-i', url, '-c', 'copy', '-bsf:a', 'aac_adtstoasc', str(filepath)]

                result = subprocess.run(cmd, capture_output=True, text=True)
                if result.returncode == 0:
                    print(f"✅ Saved: {filepath}")
                else:
                    raise Exception(f"ffmpeg failed: {result.stderr[:200]}")
            else:
                # Fall back to yt-dlp
                print("   💡 ffmpeg not found. Using yt-dlp instead...")
                print("   Install ffmpeg for better HLS support: brew install ffmpeg")
                cmd = ['yt-dlp', '-o', str(filepath), url]
                subprocess.run(cmd, check=True)
                print(f"✅ Saved: {filepath}")

        except FileNotFoundError:
            print("❌ Neither ffmpeg nor yt-dlp found.")
            print("   Install with: brew install ffmpeg  OR  pip install yt-dlp")
        except Exception as e:
            print(f"❌ Error downloading HLS: {str(e)[:200]}")

    def _get_filename(self, url, index, response=None):
        """Generate filename for download"""
        # Try to get filename from Content-Disposition header
        if response:
            content_disp = response.headers.get('Content-Disposition', '')
            if 'filename=' in content_disp:
                filename = content_disp.split('filename=')[-1].strip('"')
                return filename

        # Extract from URL
        path = urlparse(url).path
        filename = os.path.basename(path)

        # If no good filename, generate one
        if not filename or '.' not in filename:
            ext = self._guess_extension(response)
            filename = f"video_{index + 1}{ext}"

        return filename

    def _guess_extension(self, response):
        """Guess file extension from content type"""
        if not response:
            return '.mp4'

        content_type = response.headers.get('Content-Type', '')
        if 'mp4' in content_type:
            return '.mp4'
        elif 'webm' in content_type:
            return '.webm'
        elif 'x-matroska' in content_type:
            return '.mkv'
        return '.mp4'

    async def run(self, use_persistent_login=True):
        """Main execution method"""
        print("🤖 Video Downloader Agent Starting...")
        print(f"📂 Download directory: {self.download_dir}")
        print(f"🌐 Target URL: {self.base_url}\n")

        async with async_playwright() as p:
            if use_persistent_login:
                # Use a persistent browser context to save login state
                user_data_dir = os.path.expanduser("~/.video_downloader_profile")
                os.makedirs(user_data_dir, exist_ok=True)

                print(f"🔐 Using persistent login (saved browser session)...")
                if not os.path.exists(os.path.join(user_data_dir, "Default")):
                    print(f"   📝 First time setup: Please log in with devfromusc@gmail.com")
                    print(f"   💾 Your login will be saved for future runs\n")
                else:
                    print(f"   ✅ Using saved login session\n")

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
            else:
                # Launch browser (headful so user can log in)
                browser = await p.chromium.launch(headless=False)
                context = await browser.new_context(
                    viewport={'width': 1920, 'height': 1080},
                    user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
                )
                page = await context.new_page()

            # Navigate to page
            print(f"🌐 Navigating to {self.base_url}...")
            await page.goto(self.base_url, wait_until='domcontentloaded')

            # Handle authentication
            await self.authenticate(page)

            # Extract videos
            videos = await self.extract_video_urls(page)

            if not videos:
                print("\n⚠️  No videos found on the page.")
                print("   This could mean:")
                print("   1. You're not logged in properly")
                print("   2. The videos are in a different section")
                print("   3. The platform uses a custom video delivery method")
                print("\n💡 Try navigating to the specific lesson/video page manually")
                print("   and the agent will detect videos on that page.")

                # No videos found
                print("\n❌ No videos detected on this page.")
                print("   Make sure you navigated to a specific lesson page with a video player.")

            # Get cookies for authenticated downloads
            cookies = await context.cookies()

            # Download all videos
            if videos:
                print(f"\n{'='*60}")
                print(f"Starting download of {len(videos)} video(s)")
                print(f"{'='*60}")

                for i, video in enumerate(videos):
                    await self.download_video(video, i, cookies)

                print(f"\n{'='*60}")
                print(f"✅ Download complete!")
                print(f"📂 Videos saved to: {self.download_dir}")
                print(f"{'='*60}")

            # Close browser/context
            if use_persistent_login:
                await context.close()
            else:
                await browser.close()

async def main():
    """Entry point"""
    # Configuration
    URL = "https://platform.outskill.com/c/ai-engineering-fellowship/"
    DOWNLOAD_DIR = os.getcwd()  # Current directory

    # Create and run agent
    agent = VideoDownloaderAgent(URL, DOWNLOAD_DIR)
    await agent.run()

if __name__ == "__main__":
    print("""
╔══════════════════════════════════════════════════════════════╗
║           Video Downloader AI Agent                          ║
║                                                              ║
║  ⚠️  IMPORTANT NOTICE:                                        ║
║  • Only download videos you have legitimate access to       ║
║  • Respect the platform's Terms of Service                  ║
║  • This is for personal educational use only                ║
║  • Do not redistribute downloaded content                   ║
╚══════════════════════════════════════════════════════════════╝
    """)

    asyncio.run(main())
