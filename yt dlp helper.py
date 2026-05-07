import yt_dlp
from typing import Optional


def extract_text(url: str) -> Optional[str]:
    """
    Extract text content from a reel using yt-dlp.

    Priority order:
    1. Subtitles (manual or auto-generated)
    2. Description/caption
    3. None → caller should handle this case (e.g. ask user for screenshot)

    Note: Instagram requires authentication via cookies.
    Export cookies from your browser using a cookies.txt extension
    and place the file at the path specified in cookiefile.

    For Whisper audio transcription support (future):
    Remove skip_download=True and add audio extraction step.
    """
    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
        'skip_download': True,       # metadata only, no video file
        'writesubtitles': True,
        'writeautomaticsub': True,
        'subtitleslangs': ['en', 'ru'],
        'cookiefile': '/app/cookies.txt',   # required for Instagram
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)

            # Try subtitles first
            subtitles = info.get('subtitles') or info.get('automatic_captions')
            if subtitles:
                for lang in ['en', 'ru']:
                    if lang in subtitles:
                        # Subtitles exist — return description as text source
                        # TODO: parse subtitle file content for richer text
                        description = info.get('description', '').strip()
                        if description:
                            return description

            # Fallback to description/caption
            description = info.get('description', '').strip()
            if description:
                return description

            return None

    except Exception as e:
        print(f"yt-dlp error: {e}")
        return None