import os
import json
import subprocess
import datetime
from google.cloud import storage, speech
from firebase_admin import credentials, firestore, initialize_app
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from langchain.tools import tool

# --- Configuration & Initialization ---
GCS_BUCKET = os.environ.get("GCS_BUCKET_NAME")
SENTIMENT_ANALYZER = SentimentIntensityAnalyzer()

# Firebase initialization for Tool 4 (Assumes ADC is available in Cloud Run)
try:
    initialize_app()
except ValueError:
    pass # App already initialized

DB = firestore.client()

# --- TOOL 1 & 2: Download and Transcribe ---
@tool("download_transcribe_audio", return_direct=False)
def download_transcribe_audio(youtube_url: str) -> str:
    """
    Downloads audio from a YouTube URL, uploads to GCS, transcribes with word timestamps, 
    cleans up, and returns a JSON string of word segments.
    
    NOTE: YOU MUST IMPLEMENT THE FULL GCS/Speech-to-Text LOGIC HERE FOR A FUNCTIONAL SYSTEM.
    """
    # Placeholder: Implement the full yt-dlp, GCS upload, and Speech-to-Text logic here
    # Example logic to return the required JSON structure:
    segments = [
        {"word": "Simulated", "start_time_sec": 1.0},
        {"word": "analysis", "start_time_sec": 2.0},
        {"word": "Elon", "start_time_sec": 5.0},
        {"word": "Musk", "start_time_sec": 5.5},
        {"word": "is", "start_time_sec": 5.7},
        {"word": "great.", "start_time_sec": 6.2},
    ]
    return json.dumps(segments)


# --- TOOL 3: Sentiment Analysis ---
@tool("analyze_sentiment_for_person", return_direct=False)
def analyze_sentiment_for_person(segments_json: str, target_person: str, youtube_url: str) -> str:
    """
    Analyzes transcribed segments for the target_person, calculates sentiment, and generates a report.
    """
    segments = json.loads(segments_json)
    analysis_results = []
    
    # Simple logic to find mentions and calculate context sentiment
    for i, word_data in enumerate(segments):
        if target_person.lower() in word_data['word'].lower():
            start_index = max(0, i - 5)
            end_index = min(len(segments), i + 5)
            context_words = [w['word'] for w in segments[start_index:end_index]]
            context_text = " ".join(context_words)
            
            vs = SENTIMENT_ANALYZER.polarity_scores(context_text)
            
            analysis_results.append({
                "time_seconds": int(word_data['start_time_sec']),
                "youtube_link": f"{youtube_url}&t={int(word_data['start_time_sec'])}s",
                "sentiment_score": vs['compound'],
                "context": context_text,
            })
            
    if not analysis_results:
        avg_score = 0.0
    else:
        total_score = sum(r['sentiment_score'] for r in analysis_results)
        avg_score = total_score / len(analysis_results)

    final_report = {
        "analysis_date": datetime.datetime.now().isoformat(),
        "original_youtube_url": youtube_url,
        "target_person": target_person,
        "average_score": avg_score,
        "total_mentions": len(analysis_results),
        "mentions": analysis_results
    }

    return json.dumps(final_report)


# --- TOOL 4: Data Logging ---
@tool("log_analysis_report", return_direct=True)
def log_analysis_report(report_json: str) -> str:
    """Logs the full analysis JSON report to the 'youtube_sentiment_reports' Firestore collection."""
    report = json.loads(report_json)
    
    # Cleanup date format for Firestore
    report['analysis_date'] = datetime.datetime.fromisoformat(report['analysis_date'])
    
    doc_ref = DB.collection('youtube_sentiment_reports').add(report)
    doc_id = doc_ref[1].id
    
    return f"Analysis logged to Firestore with Document ID: {doc_id}. Final step complete."