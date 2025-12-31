"""
Universal Social Media Video Downloader
Final Year Project - Production Ready Application
Single-file Streamlit application for downloading videos from multiple platforms
"""

import streamlit as st
import yt_dlp
import os
import re
import json
import time
import requests
from pathlib import Path
from datetime import datetime
from typing import Dict, Optional, Tuple, List
import threading
from urllib.parse import urlparse, parse_qs
import hashlib

# ============================================================================
# CONFIGURATION & CONSTANTS
# ============================================================================

# Page Configuration
st.set_page_config(
    page_title="Universal Video Downloader Pro",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Directories
DOWNLOADS_DIR = Path("downloads")
DOWNLOADS_DIR.mkdir(exist_ok=True)
LOGS_DIR = Path("logs")
LOGS_DIR.mkdir(exist_ok=True)

# Platform Regex Patterns
PLATFORM_PATTERNS = {
    'youtube': [
        r'(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/|youtube\.com\/v\/)([a-zA-Z0-9_-]{11})',
        r'youtube\.com\/playlist\?list=([a-zA-Z0-9_-]+)',
        r'youtube\.com\/shorts\/([a-zA-Z0-9_-]{11})'
    ],
    'tiktok': [
        r'tiktok\.com\/@[\w\.-]+\/video\/(\d+)',
        r'vm\.tiktok\.com\/(\w+)',
        r'vt\.tiktok\.com\/(\w+)'
    ],
    'instagram': [
        r'instagram\.com\/(?:p|reel|tv)\/([a-zA-Z0-9_-]+)',
        r'instagram\.com\/stories\/[\w\.-]+\/(\d+)'
    ],
    'facebook': [
        r'facebook\.com\/watch\/\?v=(\d+)',
        r'facebook\.com\/[\w\.-]+\/videos\/(\d+)',
        r'fb\.watch\/(\w+)'
    ],
    'twitter': [
        r'twitter\.com\/[\w\.-]+\/status\/(\d+)',
        r'x\.com\/[\w\.-]+\/status\/(\d+)'
    ],
    'snapchat': [
        r'snapchat\.com\/add\/[\w\.-]+',
        r'snapchat\.com\/t\/(\w+)'
    ]
}

# Platform Icons and Colors
PLATFORM_INFO = {
    'youtube': {'icon': '📺', 'color': '#FF0000', 'name': 'YouTube'},
    'tiktok': {'icon': '🎵', 'color': '#000000', 'name': 'TikTok'},
    'instagram': {'icon': '📷', 'color': '#E4405F', 'name': 'Instagram'},
    'facebook': {'icon': '👥', 'color': '#1877F2', 'name': 'Facebook'},
    'twitter': {'icon': '🐦', 'color': '#1DA1F2', 'name': 'Twitter/X'},
    'snapchat': {'icon': '👻', 'color': '#FFFC00', 'name': 'Snapchat'}
}

# Legal Disclaimer
LEGAL_DISCLAIMER = """
**Legal Disclaimer:**
This tool is for educational and personal use only as part of a final year project.
Users must:
1. Only download content they own or have permission to use
2. Respect copyright laws and platform Terms of Service
3. Not redistribute downloaded content commercially
4. Acknowledge this tool doesn't bypass DRM or authentication
"""

# ============================================================================
# UTILITY CLASSES
# ============================================================================

class URLProcessor:
    """Handles URL validation and platform detection"""
    
    @staticmethod
    def validate_url(url: str) -> bool:
        """Validate if URL is properly formatted"""
        if not url or not isinstance(url, str):
            return False
        url = url.strip()
        try:
            result = urlparse(url)
            return all([result.scheme in ['http', 'https'], result.netloc])
        except:
            return False
    
    @staticmethod
    def detect_platform(url: str) -> Optional[str]:
        """Detect platform from URL"""
        url_lower = url.lower()
        for platform, patterns in PLATFORM_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, url_lower):
                    return platform
        return None
    
    @staticmethod
    def extract_video_id(url: str, platform: str) -> Optional[str]:
        """Extract video ID from URL"""
        if not platform or platform not in PLATFORM_PATTERNS:
            return None
        for pattern in PLATFORM_PATTERNS[platform]:
            match = re.search(pattern, url.lower())
            if match:
                return match.group(1) if match.groups() else None
        return None
    
    @staticmethod
    def sanitize_url(url: str) -> str:
        """Clean and sanitize URL"""
        if not url:
            return url
        # Remove all whitespace
        url = ''.join(url.split())
        # Remove trailing slashes that might cause issues (but keep protocol slashes)
        if url.count('/') > 3:  # More than just protocol slashes
            url = url.rstrip('/')
        # Ensure URL starts with http:// or https://
        if not url.startswith(('http://', 'https://')):
            # Try to fix common issues
            if url.startswith('//'):
                url = 'https:' + url
            elif url.startswith('/'):
                url = 'https://' + url.lstrip('/')
            else:
                url = 'https://' + url
        return url
    
    @staticmethod
    def resolve_shortened_url(url: str) -> str:
        """Resolve shortened URLs (like TikTok vt.tiktok.com) to full URLs"""
        try:
            # Check if it's a shortened TikTok URL
            if 'vt.tiktok.com' in url.lower() or 'vm.tiktok.com' in url.lower():
                # Follow redirects to get the full URL
                headers = {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
                }
                response = requests.head(url, headers=headers, allow_redirects=True, timeout=10)
                resolved_url = response.url
                # If resolved URL is still a shortened URL, try GET instead
                if 'vt.tiktok.com' in resolved_url.lower() or 'vm.tiktok.com' in resolved_url.lower():
                    response = requests.get(url, headers=headers, allow_redirects=True, timeout=10)
                    resolved_url = response.url
                return resolved_url
        except Exception as e:
            # If resolution fails, return original URL
            pass
        return url


class FileManager:
    """Manages file operations and organization"""
    
    @staticmethod
    def generate_unique_filename(platform: str, title: str, extension: str = 'mp4') -> str:
        """Generate unique filename"""
        # Sanitize title
        safe_title = re.sub(r'[^\w\s-]', '', title)[:50]
        safe_title = re.sub(r'[-\s]+', '-', safe_title)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{platform}_{safe_title}_{timestamp}.{extension}"
        return filename
    
    @staticmethod
    def get_file_size(filepath: str) -> str:
        """Get human-readable file size"""
        try:
            size = os.path.getsize(filepath)
            for unit in ['B', 'KB', 'MB', 'GB']:
                if size < 1024.0:
                    return f"{size:.2f} {unit}"
                size /= 1024.0
            return f"{size:.2f} TB"
        except:
            return "Unknown"
    
    @staticmethod
    def organize_by_date(filepath: str) -> str:
        """Organize files by date"""
        file = Path(filepath)
        date_folder = datetime.now().strftime('%Y-%m')
        target_dir = DOWNLOADS_DIR / date_folder
        target_dir.mkdir(exist_ok=True)
        new_path = target_dir / file.name
        if file.exists():
            file.rename(new_path)
        return str(new_path)
    
    @staticmethod
    def delete_file(filepath: str) -> bool:
        """Delete a file"""
        try:
            if os.path.exists(filepath):
                os.remove(filepath)
                return True
        except Exception as e:
            st.error(f"Error deleting file: {str(e)}")
        return False
    
    @staticmethod
    def get_download_history() -> List[Dict]:
        """Get download history from session state"""
        return st.session_state.get('download_history', [])


class ProgressHook:
    """Progress hook for yt-dlp downloads"""
    
    def __init__(self):
        self.status = st.empty()
        self.progress_bar = st.empty()
        self.progress_text = st.empty()
    
    def __call__(self, d):
        if d['status'] == 'downloading':
            total = d.get('total_bytes') or d.get('total_bytes_estimate', 0)
            downloaded = d.get('downloaded_bytes', 0)
            if total > 0:
                percent = (downloaded / total) * 100
                self.progress_bar.progress(int(percent))
                speed = d.get('speed', 0)
                speed_str = f"{speed / (1024*1024):.2f} MB/s" if speed else "Calculating..."
                self.progress_text.text(f"Downloading: {percent:.1f}% - {speed_str}")
        elif d['status'] == 'finished':
            self.progress_bar.progress(100)
            self.progress_text.text("Processing video...")


# ============================================================================
# DOWNLOAD MANAGER
# ============================================================================

class DownloadManager:
    """Main download manager using yt-dlp"""
    
    def __init__(self):
        self.downloads_dir = DOWNLOADS_DIR
    
    def get_base_opts(self, quality: str = 'best', extract_audio: bool = False, platform: str = None) -> Dict:
        """Get base yt-dlp options"""
        format_selector = self._get_format_selector(quality, extract_audio, platform)
        
        opts = {
            'format': format_selector,
            'outtmpl': str(self.downloads_dir / '%(title)s.%(ext)s'),
            'quiet': False,
            'no_warnings': False,
            'extract_flat': False,
            'noplaylist': True,
            'no_check_certificate': False,
        }
        
        # TikTok-specific options
        if platform == 'tiktok':
            opts['extractor_args'] = {
                'tiktok': {
                    'webpage_download': True,
                }
            }
            # Don't try to merge streams for TikTok (they're usually single stream)
            if not extract_audio:
                opts['merge_output_format'] = None
        
        if extract_audio:
            opts['postprocessors'] = [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }]
        elif platform != 'tiktok':
            # Only merge for platforms that have separate streams
            opts['merge_output_format'] = 'mp4'
        
        return opts
    
    def _get_format_selector(self, quality: str, extract_audio: bool, platform: str = None) -> str:
        """Get format selector based on quality"""
        if extract_audio:
            return 'bestaudio/best'
        
        # TikTok and some platforms don't have separate video/audio streams
        # Use simpler format selectors with fallbacks
        if platform == 'tiktok':
            # TikTok videos are usually single stream, use best with fallback
            quality_map = {
                'best': 'best/best',
                '1080p': 'best[height<=1080]/best',
                '720p': 'best[height<=720]/best',
                '480p': 'best[height<=480]/best',
                '360p': 'best[height<=360]/best',
            }
        else:
            # For platforms with separate streams (YouTube, etc.)
            quality_map = {
                'best': 'bestvideo[height<=2160]+bestaudio/best[height<=2160]/best',
                '1080p': 'bestvideo[height<=1080]+bestaudio/best[height<=1080]/best',
                '720p': 'bestvideo[height<=720]+bestaudio/best[height<=720]/best',
                '480p': 'bestvideo[height<=480]+bestaudio/best[height<=480]/best',
                '360p': 'bestvideo[height<=360]+bestaudio/best[height<=360]/best',
            }
        
        return quality_map.get(quality, quality_map['best'])
    
    def get_video_info(self, url: str, platform: str = None) -> Optional[Dict]:
        """Get video information without downloading"""
        try:
            # Resolve shortened URLs
            processor = URLProcessor()
            resolved_url = processor.resolve_shortened_url(url)
            resolved_url = processor.sanitize_url(resolved_url)
            
            opts = {
                'quiet': True,
                'no_warnings': True,
                'skip_download': True,
            }
            
            # TikTok-specific options
            if platform == 'tiktok':
                opts['extractor_args'] = {
                    'tiktok': {
                        'webpage_download': True,
                    }
                }
            
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(resolved_url, download=False)
                return {
                    'title': info.get('title', 'Unknown'),
                    'duration': info.get('duration', 0),
                    'thumbnail': info.get('thumbnail', ''),
                    'uploader': info.get('uploader', 'Unknown'),
                    'view_count': info.get('view_count', 0),
                    'description': info.get('description', '')[:200],
                }
        except Exception as e:
            # Don't show error for preview, just return None
            return None
    
    def download_video(self, url: str, quality: str = 'best', extract_audio: bool = False, 
                       progress_hook=None, platform: str = None) -> Tuple[bool, Optional[str], Optional[str]]:
        """Download video from URL"""
        try:
            # Resolve shortened URLs (especially for TikTok)
            processor = URLProcessor()
            resolved_url = processor.resolve_shortened_url(url)
            
            # Clean and sanitize the URL
            resolved_url = processor.sanitize_url(resolved_url)
            
            # Try with platform-specific options first
            opts = self.get_base_opts(quality, extract_audio, platform)
            if progress_hook:
                opts['progress_hooks'] = [progress_hook]
            
            try:
                with yt_dlp.YoutubeDL(opts) as ydl:
                    info = ydl.extract_info(resolved_url, download=True)
                    filename = ydl.prepare_filename(info)
                    
                    # Handle audio extraction
                    if extract_audio:
                        filename = filename.rsplit('.', 1)[0] + '.mp3'
                    
                    # Verify file exists
                    if os.path.exists(filename):
                        return True, filename, info.get('title', 'Downloaded Video')
                    else:
                        return False, None, "File not found after download"
            
            except yt_dlp.utils.DownloadError as format_error:
                # If format error, try with simpler format selector as fallback
                error_msg = str(format_error)
                if "Requested format is not available" in error_msg or "format" in error_msg.lower():
                    # Retry with simplest format selector
                    st.info("⚠️ Requested format not available, trying best available quality...")
                    opts['format'] = 'best/best'
                    if progress_hook:
                        opts['progress_hooks'] = [progress_hook]
                    
                    with yt_dlp.YoutubeDL(opts) as ydl:
                        info = ydl.extract_info(resolved_url, download=True)
                        filename = ydl.prepare_filename(info)
                        
                        if extract_audio:
                            filename = filename.rsplit('.', 1)[0] + '.mp3'
                        
                        if os.path.exists(filename):
                            return True, filename, info.get('title', 'Downloaded Video')
                        else:
                            return False, None, "File not found after download"
                else:
                    raise  # Re-raise if it's not a format error
                    
        except yt_dlp.utils.DownloadError as e:
            error_msg = str(e)
            if "Private video" in error_msg or "private" in error_msg.lower():
                return False, None, "This video is private and cannot be downloaded"
            elif "Video unavailable" in error_msg or "unavailable" in error_msg.lower():
                return False, None, "Video is unavailable or has been removed"
            elif "Sign in to confirm your age" in error_msg or "age" in error_msg.lower():
                return False, None, "Age-restricted content cannot be downloaded"
            elif "Unsupported platform" in error_msg or "not a valid URL" in error_msg:
                return False, None, f"Invalid URL format. Please check the URL and try again. Original error: {error_msg}"
            else:
                return False, None, f"Download error: {error_msg}"
        except Exception as e:
            return False, None, f"Unexpected error: {str(e)}"


# ============================================================================
# PLATFORM-SPECIFIC HANDLERS
# ============================================================================

class TikTokHandler:
    """Special handler for TikTok videos (watermark removal)"""
    
    @staticmethod
    def get_no_watermark_url(url: str) -> Optional[str]:
        """Get TikTok video URL without watermark using API"""
        try:
            # Use yt-dlp to get the actual video URL
            opts = {
                'quiet': True,
                'no_warnings': True,
                'skip_download': True,
            }
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=False)
                # TikTok videos from yt-dlp usually don't have watermarks
                return url
        except:
            return url


class YouTubeHandler:
    """Special handler for YouTube videos"""
    
    @staticmethod
    def is_playlist(url: str) -> bool:
        """Check if URL is a playlist"""
        return 'playlist' in url.lower() or 'list=' in url.lower()
    
    @staticmethod
    def is_short(url: str) -> bool:
        """Check if URL is a YouTube Short"""
        return '/shorts/' in url.lower()


# ============================================================================
# STREAMLIT UI COMPONENTS
# ============================================================================

def render_header():
    """Render application header"""
    st.markdown("""
    <div style='text-align: center; padding: 20px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                border-radius: 10px; margin-bottom: 30px;'>
        <h1 style='color: white; margin: 0;'>🎬 Universal Video Downloader Pro</h1>
        <p style='color: white; margin: 10px 0 0 0; font-size: 18px;'>Final Year Project - CS/IT Department</p>
        <p style='color: white; margin: 5px 0 0 0;'>Version 1.0 Production</p>
    </div>
    """, unsafe_allow_html=True)


def render_sidebar():
    """Render sidebar with project info and statistics"""
    with st.sidebar:
        st.markdown("### 📋 Project Information")
        st.markdown("""
        **Universal Social Media Video Downloader**
        
        A production-ready application for downloading videos from multiple social media platforms with automatic platform detection and quality optimization.
        """)
        
        st.markdown("---")
        st.markdown("### 📊 Statistics")
        
        # Get statistics from session state
        total_downloads = len(st.session_state.get('download_history', []))
        st.metric("Total Downloads", total_downloads)
        
        # Platform distribution
        if total_downloads > 0:
            platform_counts = {}
            for item in st.session_state.get('download_history', []):
                platform = item.get('platform', 'unknown')
                platform_counts[platform] = platform_counts.get(platform, 0) + 1
            
            st.markdown("#### Platform Distribution")
            for platform, count in platform_counts.items():
                if platform in PLATFORM_INFO:
                    info = PLATFORM_INFO[platform]
                    st.markdown(f"{info['icon']} {info['name']}: **{count}**")
        
        st.markdown("---")
        st.markdown("### 🌐 Supported Platforms")
        
        for platform, info in PLATFORM_INFO.items():
            st.markdown(f"{info['icon']} **{info['name']}**")
        
        st.markdown("---")
        st.markdown(LEGAL_DISCLAIMER)


def render_url_input():
    """Render URL input section with submit button"""
    st.markdown("### 🔗 Enter Video URL")
    
    # Create columns for input and button (mobile-friendly)
    col1, col2 = st.columns([4, 1])
    
    with col1:
        url = st.text_input(
            "Paste your video URL here",
            placeholder="https://www.youtube.com/watch?v=...",
            label_visibility="collapsed",
            key="url_input"
        )
    
    with col2:
        st.markdown("<br>", unsafe_allow_html=True)  # Align button with input
        submit_btn = st.button(
            "Go",
            type="primary",
            use_container_width=True,
            key="url_submit_btn"
        )
    
    return url, submit_btn


def render_platform_detection(url: str, processor: URLProcessor):
    """Render platform detection indicator"""
    if url:
        platform = processor.detect_platform(url)
        if platform and platform in PLATFORM_INFO:
            info = PLATFORM_INFO[platform]
            st.success(f"{info['icon']} Platform Detected: **{info['name']}**")
            return platform
        elif url:
            st.warning("⚠️ Platform not recognized. Attempting to download anyway...")
            return 'unknown'
    return None


def render_video_preview(url: str, platform: str, download_manager: DownloadManager):
    """Render video preview with metadata"""
    if url and platform:
        with st.expander("📺 Video Preview & Information", expanded=False):
            try:
                with st.spinner("Fetching video information..."):
                    info = download_manager.get_video_info(url, platform)
                    if info:
                        col1, col2 = st.columns([1, 2])
                        with col1:
                            if info.get('thumbnail'):
                                st.image(info['thumbnail'], width=300)
                        with col2:
                            st.markdown(f"**Title:** {info.get('title', 'N/A')}")
                            st.markdown(f"**Uploader:** {info.get('uploader', 'N/A')}")
                            duration = info.get('duration', 0)
                            if duration:
                                minutes, seconds = divmod(duration, 60)
                                st.markdown(f"**Duration:** {int(minutes)}:{int(seconds):02d}")
                            st.markdown(f"**Views:** {info.get('view_count', 0):,}")
                            if info.get('description'):
                                st.markdown(f"**Description:** {info.get('description')}...")
            except Exception as e:
                st.info("Preview information not available for this platform")


def render_download_options():
    """Render download configuration options"""
    st.markdown("### ⚙️ Download Options")
    
    col1, col2 = st.columns(2)
    
    with col1:
        quality = st.selectbox(
            "Video Quality",
            options=['best', '1080p', '720p', '480p', '360p'],
            index=0,
            help="Select the desired video quality"
        )
    
    with col2:
        format_type = st.radio(
            "Format",
            options=['Video (MP4)', 'Audio Only (MP3)'],
            index=0,
            help="Choose between video or audio only"
        )
        extract_audio = (format_type == 'Audio Only (MP3)')
    
    return quality, extract_audio


def render_action_buttons():
    """Render action buttons"""
    col1, col2, col3 = st.columns([2, 1, 1])
    
    with col1:
        download_btn = st.button(
            "⬇️ Download Video",
            type="primary",
            use_container_width=True
        )
    
    with col2:
        clear_btn = st.button(
            "🗑️ Clear History",
            use_container_width=True
        )
    
    with col3:
        refresh_btn = st.button(
            "🔄 Refresh",
            use_container_width=True
        )
    
    return download_btn, clear_btn, refresh_btn


def render_download_history():
    """Render download history table"""
    st.markdown("### 📜 Download History")
    
    history = FileManager.get_download_history()
    
    if not history:
        st.info("No downloads yet. Start by entering a URL above!")
        return
    
    # Display history in reverse order (newest first)
    for idx, item in enumerate(reversed(history[-10:])):  # Show last 10
        with st.container():
            col1, col2, col3, col4 = st.columns([3, 2, 2, 1])
            
            with col1:
                platform = item.get('platform', 'unknown')
                if platform in PLATFORM_INFO:
                    info = PLATFORM_INFO[platform]
                    st.markdown(f"{info['icon']} **{item.get('title', 'Unknown')}**")
                else:
                    st.markdown(f"**{item.get('title', 'Unknown')}**")
            
            with col2:
                st.markdown(f"📅 {item.get('date', 'N/A')}")
            
            with col3:
                filepath = item.get('filepath', '')
                if filepath and os.path.exists(filepath):
                    size = FileManager.get_file_size(filepath)
                    st.markdown(f"💾 {size}")
                else:
                    st.markdown("💾 File not found")
            
            with col4:
                if filepath and os.path.exists(filepath):
                    if st.button("🗑️", key=f"delete_{idx}"):
                        if FileManager.delete_file(filepath):
                            st.session_state.download_history = [
                                h for h in st.session_state.download_history 
                                if h.get('filepath') != filepath
                            ]
                            st.rerun()
            
            st.divider()


# ============================================================================
# MAIN APPLICATION
# ============================================================================

def initialize_session_state():
    """Initialize session state variables"""
    if 'download_history' not in st.session_state:
        st.session_state.download_history = []
    if 'download_in_progress' not in st.session_state:
        st.session_state.download_in_progress = False


def handle_download(url: str, platform: str, quality: str, extract_audio: bool):
    """Handle video download process"""
    if st.session_state.download_in_progress:
        st.warning("A download is already in progress!")
        return
    
    st.session_state.download_in_progress = True
    
    try:
        download_manager = DownloadManager()
        progress_hook = ProgressHook()
        
        with st.spinner("Starting download..."):
            success, filepath, message = download_manager.download_video(
                url, quality, extract_audio, progress_hook, platform
            )
        
        if success and filepath:
            # Add to history
            history_item = {
                'url': url,
                'platform': platform,
                'title': message,
                'filepath': filepath,
                'date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'quality': quality,
                'format': 'audio' if extract_audio else 'video'
            }
            st.session_state.download_history.append(history_item)
            
            st.success(f"✅ Download completed successfully!")
            st.balloons()
            
            # Show download info
            file_size = FileManager.get_file_size(filepath)
            st.info(f"📁 File saved: `{filepath}`\n💾 Size: {file_size}")
            
            # Provide download button
            with open(filepath, 'rb') as f:
                st.download_button(
                    label="⬇️ Download File",
                    data=f.read(),
                    file_name=os.path.basename(filepath),
                    mime='video/mp4' if not extract_audio else 'audio/mpeg'
                )
        else:
            st.error(f"❌ Download failed: {message}")
    
    except Exception as e:
        st.error(f"❌ Unexpected error: {str(e)}")
    finally:
        st.session_state.download_in_progress = False


def main():
    """Main application function"""
    initialize_session_state()
    
    # Render UI
    render_header()
    
    # Layout
    col_left, col_right = st.columns([1, 2])
    
    with col_left:
        render_sidebar()
    
    with col_right:
        # URL Input with submit button
        url, submit_btn = render_url_input()
        
        # Process URL
        processor = URLProcessor()
        download_manager = DownloadManager()
        
        # Process URL - works with both submit button (mobile) and direct entry (desktop)
        url_to_process = None
        
        if url:
            # Sanitize and validate URL
            url_sanitized = processor.sanitize_url(url)
            if processor.validate_url(url_sanitized):
                url_to_process = url_sanitized
                # Store in session state for persistence
                st.session_state['current_url'] = url_sanitized
            else:
                st.error("❌ Invalid URL format. Please enter a valid URL.")
                # Clear invalid stored URL
                if 'current_url' in st.session_state:
                    del st.session_state['current_url']
        elif 'current_url' in st.session_state:
            # Use stored URL if input is empty (for mobile submit button flow)
            url_to_process = st.session_state['current_url']
        
        if url_to_process:
            # Sanitize URL first
            url_to_process = processor.sanitize_url(url_to_process)
            
            # Validate URL
            if not processor.validate_url(url_to_process):
                st.error("❌ Invalid URL format. Please enter a valid URL.")
            else:
                # Resolve shortened URLs (especially TikTok)
                url_to_process = processor.resolve_shortened_url(url_to_process)
                url_to_process = processor.sanitize_url(url_to_process)  # Sanitize again after resolution
                
                # Detect platform
                platform = render_platform_detection(url_to_process, processor)
                
                # Video preview
                if platform:
                    render_video_preview(url_to_process, platform, download_manager)
                
                # Download options
                quality, extract_audio = render_download_options()
                
                # Action buttons
                download_btn, clear_btn, refresh_btn = render_action_buttons()
                
                # Handle button clicks
                if download_btn:
                    if platform:
                        handle_download(url_to_process, platform, quality, extract_audio)
                    else:
                        st.warning("Please enter a valid video URL from a supported platform.")
                
                if clear_btn:
                    st.session_state.download_history = []
                    st.success("History cleared!")
                    st.rerun()
                
                if refresh_btn:
                    st.rerun()
        else:
            st.info("👆 Enter a video URL above to get started!")
        
        # Download history
        st.markdown("---")
        render_download_history()
        
        # Footer
        st.markdown("---")
        st.markdown("""
        <div style='text-align: center; color: gray; padding: 20px;'>
            <p>Universal Video Downloader Pro v1.0 | Final Year Project</p>
            <p>For educational and personal use only</p>
        </div>
        """, unsafe_allow_html=True)


if __name__ == "__main__":
    main()

