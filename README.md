# Universal Social Media Video Downloader

A production-ready Streamlit application for downloading videos from multiple social media platforms with automatic platform detection and quality optimization.

## 🎯 Features

- **Multi-Platform Support**: YouTube, TikTok, Instagram, Facebook, Twitter/X, Snapchat
- **Automatic Platform Detection**: No manual selection needed
- **Quality Selection**: Choose from 360p to 4K (best available)
- **Audio Extraction**: Download audio-only as MP3
- **Progress Tracking**: Real-time download progress with speed indicators
- **Download History**: Track all your downloads
- **User-Friendly UI**: Modern, responsive interface

## 📋 Requirements

- Python 3.10 or higher
- FFmpeg installed system-wide
- 2GB RAM minimum
- 500MB free storage for downloads folder

## 🚀 Installation

1. Clone or download this repository
2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Install FFmpeg:
   - **Windows**: Download from [ffmpeg.org](https://ffmpeg.org/download.html) and add to PATH
   - **Linux**: `sudo apt-get install ffmpeg`
   - **macOS**: `brew install ffmpeg`

4. Create downloads directory (automatically created on first run)

## 🏃 Running the Application

```bash
streamlit run app.py
```

The application will open in your default browser at `http://localhost:8501`

## 📖 Usage

1. Paste any supported platform video URL in the input field
2. The platform will be automatically detected
3. Select video quality and format (video or audio)
4. Click "Download Video" button
5. Wait for download to complete
6. Click "Download File" to save to your computer

## 🌐 Supported Platforms

- **YouTube**: Videos, Shorts, Playlists
- **TikTok**: Public videos (watermark-free when possible)
- **Instagram**: Reels, Posts, IGTV
- **Facebook**: Public posts, Reels, Stories
- **Twitter/X**: Tweets with video
- **Snapchat**: Public Spotlight, Stories

## ⚠️ Legal Disclaimer

This tool is for educational and personal use only as part of a final year project. Users must:
1. Only download content they own or have permission to use
2. Respect copyright laws and platform Terms of Service
3. Not redistribute downloaded content commercially
4. Acknowledge this tool doesn't bypass DRM or authentication

## 🐛 Troubleshooting

### FFmpeg not found
- Ensure FFmpeg is installed and added to system PATH
- Restart terminal/command prompt after installation

### SSL Certificate Errors
- Update your Python certificates: `pip install --upgrade certifi`

### Download Fails
- Check your internet connection
- Verify the video URL is valid and accessible
- Some videos may be private or age-restricted

### Rate Limiting
- Wait a few minutes between downloads
- Some platforms limit download frequency

## 📁 Project Structure

```
.
├── app.py              # Main application file
├── requirements.txt    # Python dependencies
├── README.md          # This file
├── downloads/         # Downloaded files (auto-created)
└── logs/              # Application logs (auto-created)
```

## 🔧 Configuration

Edit `app.py` to customize:
- Download directory location
- Default quality settings
- Supported platforms
- UI themes and colors

## 📝 Notes

- Downloads are saved in the `downloads/` folder
- File names are automatically sanitized
- Download history is stored in session state
- Large videos may take time to download

## 🎓 Final Year Project

This application serves as a complete final year project submission with:
- Production-ready code
- Comprehensive error handling
- User-friendly interface
- Complete documentation

## 📄 License

Educational use only - See legal disclaimer above.


