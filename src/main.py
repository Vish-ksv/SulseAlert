"""
SulseAlert Agent - Main Orchestrator
Production-ready Flask application for Cloud Run deployment.
"""
import os
import logging
import json
from flask import Flask, request, jsonify
from datetime import datetime

# Import production tools
from src.tools import (
    download_transcribe_audio,
    analyze_sentiment_for_person_tool,
    log_analysis_report
)
# Note: log_analysis_report is imported from src.tools.firestore_operations via __init__.py

# --- Logging Configuration ---
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s'
)
logger = logging.getLogger(__name__)

# --- Flask App ---
app = Flask(__name__)

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint for Cloud Run."""
    return jsonify({
        "status": "healthy",
        "service": "sulsealert-agent",
        "timestamp": datetime.now().isoformat()
    }), 200

@app.route('/', methods=['POST'])
def run_workflow():
    """
    Main workflow endpoint.
    Processes YouTube video URL and analyzes sentiment for target person.
    """
    try:
        # Get request data
        data = request.get_json()
        if not data:
            return jsonify({
                "status": "ERROR",
                "message": "No JSON data provided"
            }), 400
        
        youtube_url = data.get('youtube_url')
        target_person = data.get('target_person')
        
        if not youtube_url or not target_person:
            logger.error("Missing required parameters")
            return jsonify({
                "status": "ERROR",
                "message": "Missing required parameters: youtube_url and target_person"
            }), 400
        
        logger.info(f"Processing video: {youtube_url} for target: {target_person}")
        
        # Step 1: Download and transcribe audio
        logger.info("Step 1: Downloading and transcribing audio")
        try:
            segments_json = download_transcribe_audio(youtube_url, target_person=target_person)
            logger.info("Audio transcription complete")
        except Exception as e:
            logger.error(f"Transcription failed: {e}", exc_info=True)
            raise
        
        # Step 2: Analyze sentiment using dedicated agent
        logger.info("Step 2: Analyzing sentiment")
        try:
            report_json = analyze_sentiment_for_person_tool(
                segments_json=segments_json,
                target_person=target_person,
                youtube_url=youtube_url
            )
            logger.info("Sentiment analysis complete")
        except Exception as e:
            logger.error(f"Sentiment analysis failed: {e}", exc_info=True)
            raise
        
        # Step 3: Log analysis report to Firestore
        logger.info("Step 3: Logging report to Firestore")
        try:
            result_message = log_analysis_report(report_json)
            logger.info("Report logged successfully")
        except Exception as e:
            logger.error(f"Firestore logging failed: {e}", exc_info=True)
            raise
        
        # Parse report for response
        report = json.loads(report_json)
        
        response = {
            "status": "SUCCESS",
            "message": result_message,
            "youtube_url": youtube_url,
            "target_person": target_person,
            "analysis_summary": {
                "total_mentions": report.get("total_mentions", 0),
                "average_score": report.get("average_score", 0.0),
                "analysis_method": report.get("analysis_method", "LLM Agent")
            }
        }
        
        logger.info(f"Workflow completed successfully")
        return jsonify(response), 200

    except Exception as e:
        logger.error(f"Workflow execution error: {e}", exc_info=True)
        return jsonify({
            "status": "ERROR",
            "message": str(e)
        }), 500

if __name__ == "__main__":
    port = int(os.environ.get('PORT', 8080))
    logger.info(f"Starting SulseAlert Agent on port {port}")
    app.run(debug=False, host='0.0.0.0', port=port)

