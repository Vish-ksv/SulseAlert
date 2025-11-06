"""
Transcription Tool using OpenAI Whisper-1 Model
Transcribes audio files using OpenAI's Whisper API with word-level timestamps.
"""
import os
import json
import logging
from typing import Tuple, List, Dict, Any
from openai import OpenAI

# --- Configuration ---
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")

# Initialize OpenAI client
openai_client = OpenAI(api_key=OPENAI_API_KEY) if OPENAI_API_KEY else None

logger = logging.getLogger(__name__)


def transcribe_audio_whisper(audio_file_path: str) -> Tuple[List[Dict[str, Any]], str]:
    """
    Transcribes audio file using OpenAI Whisper-1 model.
    Returns word-level timestamps and full transcribed text.
    
    Args:
        audio_file_path: Path to local audio file
        
    Returns:
        Tuple of (word_segments, full_text):
        - word_segments: List of word segments with timestamps: [{"word": "...", "start_time_sec": ...}]
        - full_text: Complete transcribed text as a string
    """
    if not openai_client:
        raise ValueError("OPENAI_API_KEY environment variable not set")
    
    if not os.path.exists(audio_file_path):
        raise FileNotFoundError(f"Audio file not found: {audio_file_path}")
    
    logger.info(f"Starting transcription for {audio_file_path} using Whisper-1")
    
    try:
        # Open the audio file
        with open(audio_file_path, "rb") as audio_file:
            # Call OpenAI Whisper API with word-level timestamps
            transcription = openai_client.audio.transcriptions.create(
                model="whisper-1",
                file=audio_file,
                response_format="verbose_json",
                timestamp_granularities=["word"]
            )
        
        # Extract full text from the response
        full_text = ""
        if hasattr(transcription, 'text') and transcription.text:
            full_text = transcription.text
        elif hasattr(transcription, 'segments') and transcription.segments:
            # Fallback: join segment texts
            full_text = " ".join([segment.text for segment in transcription.segments if hasattr(segment, 'text')])
        
        # Extract word-level timestamps from the response
        word_segments = []
        
        # The verbose_json format with word timestamps returns segments with words
        if hasattr(transcription, 'words') and transcription.words:
            # New API format with words array
            for word_info in transcription.words:
                word_segments.append({
                    "word": word_info.word,
                    "start_time_sec": word_info.start
                })
        elif hasattr(transcription, 'segments') and transcription.segments:
            # Fallback: extract from segments if words not directly available
            for segment in transcription.segments:
                if hasattr(segment, 'words') and segment.words:
                    for word_info in segment.words:
                        word_segments.append({
                            "word": word_info.word,
                            "start_time_sec": word_info.start
                        })
        else:
            # Fallback: if word timestamps not available, use segment timestamps
            # This is a last resort - ideally the API should return word timestamps
            logger.warning("Word-level timestamps not available, using segment-level timestamps")
            if hasattr(transcription, 'segments') and transcription.segments:
                for segment in transcription.segments:
                    # Split segment text into words and distribute time
                    words = segment.text.split()
                    segment_duration = segment.end - segment.start
                    word_duration = segment_duration / len(words) if words else 0
                    
                    for i, word in enumerate(words):
                        word_segments.append({
                            "word": word,
                            "start_time_sec": segment.start + (i * word_duration)
                        })
            else:
                # Absolute fallback: single segment
                text = transcription.text if hasattr(transcription, 'text') else ""
                words = text.split()
                for i, word in enumerate(words):
                    word_segments.append({
                        "word": word,
                        "start_time_sec": float(i * 0.5)  # Estimate 0.5s per word
                    })
        
        # If full_text is still empty, construct it from word segments
        if not full_text and word_segments:
            full_text = " ".join([segment.get("word", "") for segment in word_segments])
        
        logger.info(f"Transcription complete: {len(word_segments)} words")
        
        return word_segments, full_text
        
    except Exception as e:
        logger.error(f"Error transcribing audio with Whisper: {e}", exc_info=True)
        raise


def transcribe_audio_file(audio_file_path: str) -> str:
    """
    Convenience function that transcribes audio and returns JSON string.
    
    Args:
        audio_file_path: Path to local audio file
        
    Returns:
        JSON string containing word segments with timestamps:
        [{"word": "...", "start_time_sec": ...}]
    """
    word_segments, _ = transcribe_audio_whisper(audio_file_path)
    return json.dumps(word_segments)

