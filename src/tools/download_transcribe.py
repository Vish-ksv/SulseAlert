"""
Tool 1 & 2: Download and Transcribe Audio
Downloads YouTube video, extracts audio, uploads to GCS, and transcribes with Whisper-1.
"""
import os
import json
import re
import time
import hashlib
import tempfile
import logging
import datetime
import shutil
from pathlib import Path
import yt_dlp
from google.cloud import storage
from src.tools.transcribe import transcribe_audio_whisper
from src.tools.firestore_operations import add_audio_metadata, update_audio_metadata_with_transcription


def check_ffmpeg_available():
    """
    Check if ffmpeg and ffprobe are available in the system PATH.
    Raises RuntimeError with helpful message if not found.
    """
    ffmpeg_path = shutil.which("ffmpeg")
    ffprobe_path = shutil.which("ffprobe")
    
    if not ffmpeg_path or not ffprobe_path:
        error_msg = (
            "ffmpeg and/or ffprobe not found. Please install ffmpeg:\n"
            "  macOS: brew install ffmpeg\n"
            "  Linux (Ubuntu/Debian): sudo apt-get install ffmpeg\n"
            "  Linux (Fedora/RHEL): sudo dnf install ffmpeg\n"
            "  Windows: Download from https://ffmpeg.org/download.html\n"
            "After installation, verify with: ffmpeg -version && ffprobe -version"
        )
        raise RuntimeError(error_msg)

# --- Configuration ---
GCS_BUCKET_NAME = os.environ.get("GCS_BUCKET_NAME")

# Audio configuration
AUDIO_FORMAT = "mp3"
AUDIO_QUALITY = "192"

# Initialize clients
storage_client = storage.Client() if GCS_BUCKET_NAME else None

logger = logging.getLogger(__name__)


def sanitize_filename(name: str) -> str:
    """Sanitize filename by removing invalid characters."""
    return re.sub(r'[\\/*?:"<>|]', "_", name)


def generate_unique_name(title: str) -> str:
    """Generate a unique filename based on title, hash, and timestamp."""
    timestamp = int(time.time())
    short_hash = hashlib.sha1(title.encode()).hexdigest()[:6]
    safe_title = sanitize_filename(title)
    return f"{safe_title}_{short_hash}_{timestamp}"


def download_youtube_audio(youtube_url: str, output_dir: str) -> dict:
    """
    Downloads audio from YouTube URL using yt-dlp.
    
    Args:
        youtube_url: YouTube video URL
        output_dir: Directory to save the audio file
        
    Returns:
        Dictionary with status, file_path, title, unique_name, and url
    """
    # Check if ffmpeg is available before proceeding
    check_ffmpeg_available()
    
    if not youtube_url:
        raise ValueError("Missing 'youtube_url' input")
    
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": os.path.join(output_dir, "%(id)s.%(ext)s"),
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": AUDIO_FORMAT,
                "preferredquality": AUDIO_QUALITY,
            }
        ],
        "quiet": True,
        "noplaylist": True,
    }
    
    try:
        # First, extract info to get title and channel info
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(youtube_url, download=False)
            title = info.get("title", "audio")
            video_id = info.get("id", "unknown")
            channel_id = info.get("channel_id") or info.get("uploader_id") or info.get("channel", "unknown")
            unique_name = generate_unique_name(title)
        
        # Set output path with unique name
        output_path = os.path.join(output_dir, f"{unique_name}.{AUDIO_FORMAT}")
        ydl_opts["outtmpl"] = output_path.replace(f".{AUDIO_FORMAT}", ".%(ext)s")
        
        # Download the audio
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([youtube_url])
        
        # Ensure file exists (yt-dlp might add extension)
        if not os.path.exists(output_path):
            # Try to find the actual downloaded file
            for file in os.listdir(output_dir):
                if file.startswith(unique_name) or video_id in file:
                    actual_path = os.path.join(output_dir, file)
                    if file.endswith(f".{AUDIO_FORMAT}"):
                        output_path = actual_path
                        break
                    # Rename if needed
                    elif os.path.isfile(actual_path):
                        new_path = actual_path.rsplit('.', 1)[0] + f".{AUDIO_FORMAT}"
                        os.rename(actual_path, new_path)
                        output_path = new_path
                        break
        
        logger.info(f"Audio downloaded: {output_path}")
        
        return {
            "status": "success",
            "file_path": output_path,
            "title": title,
            "unique_name": unique_name,
            "url": youtube_url,
            "channel_id": channel_id,
            "video_id": video_id,
        }
    
    except Exception as e:
        logger.error(f"Failed to download audio: {e}")
        raise


def upload_to_gcs(local_file_path: str, gcs_object_name: str) -> str:
    """
    Uploads audio file to Google Cloud Storage.
    
    Args:
        local_file_path: Path to local audio file
        gcs_object_name: Name for the object in GCS
        
    Returns:
        GCS URI (gs://bucket/object)
    """
    if not GCS_BUCKET_NAME:
        raise ValueError("GCS_BUCKET_NAME environment variable not set")
    
    if not storage_client:
        raise ValueError("Storage client not initialized")
    
    bucket = storage_client.bucket(GCS_BUCKET_NAME)
    blob = bucket.blob(gcs_object_name)
    
    logger.info(f"Uploading {local_file_path} to gs://{GCS_BUCKET_NAME}/{gcs_object_name}")
    blob.upload_from_filename(local_file_path)
    
    gcs_uri = f"gs://{GCS_BUCKET_NAME}/{gcs_object_name}"
    logger.info(f"Upload complete: {gcs_uri}")
    
    return gcs_uri






def download_transcribe_audio(youtube_url: str, target_person: str = None) -> str:
    """
    Downloads audio from a YouTube URL, uploads to GCS, transcribes with Whisper-1, 
    logs metadata to Firestore, cleans up, and returns a JSON string of word segments.
    
    Args:
        youtube_url: The YouTube video URL to process
        target_person: Target person name for analysis (optional, for Firestore logging)
        
    Returns:
        JSON string containing word segments with timestamps:
        [{"word": "...", "start_time_sec": ...}]
    """
    temp_dir = None
    local_audio_path = None
    
    try:
        # Create temporary directory for audio files
        temp_dir = tempfile.mkdtemp(prefix="sulsealert_audio_")
        logger.info(f"Created temp directory: {temp_dir}")
        
        # Step 1: Download YouTube audio
        logger.info(f"Downloading audio from: {youtube_url}")
        download_result = download_youtube_audio(youtube_url, temp_dir)
        local_audio_path = download_result["file_path"]
        unique_name = download_result["unique_name"]
        channel_id = download_result.get("channel_id", "unknown")
        video_id = download_result.get("video_id", "unknown")
        
        # Step 2: Upload to GCS (mandatory)
        if not GCS_BUCKET_NAME:
            raise ValueError("GCS_BUCKET_NAME environment variable must be set for audio storage")
        
        if not storage_client:
            raise ValueError("Storage client not initialized")
        
        gcs_object_name = f"audio/{unique_name}.{AUDIO_FORMAT}"
        audio_file_name = gcs_object_name  # Full path in GCS
        logger.info("Uploading audio file to GCS")
        gcs_uri = upload_to_gcs(local_audio_path, gcs_object_name)
        logger.info(f"Audio file uploaded to GCS: {gcs_uri}")
        
        # Step 3: Log audio metadata to Firestore
        audio_metadata_doc_id = None
        if target_person:
            try:
                timestamp = datetime.datetime.now()
                audio_metadata_doc_id = add_audio_metadata(
                    channel_id=channel_id,
                    youtube_url=youtube_url,
                    target_person=target_person,
                    audio_file_name=audio_file_name,
                    timestamp=timestamp
                )
                logger.info(f"Audio metadata logged to Firestore with Document ID: {audio_metadata_doc_id}")
            except Exception as e:
                logger.warning(f"Failed to log audio metadata to Firestore (non-critical): {e}")
        else:
            logger.warning("target_person not provided, skipping Firestore audio metadata logging")
        
        # Step 4: Transcribe using Whisper-1 (from local file)
        logger.info("Transcribing audio with Whisper-1")
        word_segments, transcribed_text = transcribe_audio_whisper(local_audio_path)
        
        # Step 5: Update Firestore document with transcribed text
        if audio_metadata_doc_id and transcribed_text:
            try:
                # Update Firestore document with transcribed text
                update_audio_metadata_with_transcription(audio_metadata_doc_id, transcribed_text)
                logger.info(f"Updated Firestore document {audio_metadata_doc_id} with transcribed text ({len(transcribed_text)} characters)")
            except Exception as e:
                logger.warning(f"Failed to update Firestore with transcribed text (non-critical): {e}")
        
        # Step 6: Clean up local file
        if local_audio_path and os.path.exists(local_audio_path):
            os.remove(local_audio_path)
            logger.info(f"Cleaned up local file: {local_audio_path}")
        
        # Return JSON string of word segments
        return json.dumps(word_segments)
        
    except Exception as e:
        logger.error(f"Error in download_transcribe_audio: {e}", exc_info=True)
        
        # Cleanup on error
        if local_audio_path and os.path.exists(local_audio_path):
            try:
                os.remove(local_audio_path)
            except:
                pass
        
        # Re-raise the exception
        raise
    
    finally:
        # Clean up temp directory
        if temp_dir and os.path.exists(temp_dir):
            try:
                import shutil
                shutil.rmtree(temp_dir)
                logger.info(f"Cleaned up temp directory: {temp_dir}")
            except Exception as e:
                logger.warning(f"Failed to clean up temp directory: {e}")
