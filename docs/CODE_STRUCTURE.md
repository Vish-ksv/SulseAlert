# SulseAlert Agent - Code Structure

## Repository Overview

```
SulseAlertAgent/
├── .github/
│   └── workflows/
│       └── deploy.yaml          # GitHub Actions CI/CD workflow
├── src/
│   ├── main.py                  # Main orchestrator (Flask app)
│   ├── sentiment_agent.py       # Sentiment analysis agent
│   ├── tools/                   # Workflow tools directory
│   │   ├── __init__.py          # Tools package initialization
│   │   ├── download_transcribe.py  # Download & transcribe tool
│   │   ├── sentiment_analysis.py   # Sentiment analysis tool
│   │   └── firestore_operations.py # Firestore operations
│   └── trigger_functions/
│       ├── main.py              # Cloud Function handler
│       └── requirements.txt     # Function dependencies
├── Dockerfile                   # Container image
├── requirements.txt             # Python dependencies
├── README.md                    # Project documentation
└── docs/
    ├── SETUP.md                 # Setup instructions
    ├── CODE_STRUCTURE.md        # This file
    ├── DEPLOYMENT_CHECKLIST.md  # Deployment checklist
    └── WEBSUB_SUBSCRIPTION.md   # WebSub subscription guide
```

## File Descriptions

### Root Level Files

#### `Dockerfile`
- **Purpose**: Defines the container image for the Cloud Run agent service
- **Base Image**: `python:3.10-slim`
- **Dependencies**: Installs `ffmpeg` and `libgomp1` for yt-dlp
- **Entry Point**: Runs gunicorn server on port 8080

#### `requirements.txt`
- **Purpose**: Python dependencies for the main agent service
- **Key Libraries**:
  - `Flask`, `gunicorn` - Web server
  - `google-adk` - Google Agent Development Kit for agent framework
  - `google-cloud-*` - GCP services (Storage, Speech, AI Platform)
  - `firebase-admin` - Firestore database
  - `yt-dlp` - YouTube video downloader

### Source Code (`src/`)

#### `src/main.py`
- **Purpose**: Main Flask application orchestrator
- **Components**:
  - Flask endpoints: `/` (POST) and `/health` (GET)
  - Coordinates workflow: Download → Analyze → Log
  - Error handling and logging
- **Deployment**: Cloud Run service (containerized)
- **Port**: 8080 (configurable via `PORT` env var)

#### `src/sentiment_agent.py`
- **Purpose**: Dedicated sentiment analysis agent using Google ADK
- **Components**:
  - Uses Google ADK `Agent` class
  - Uses Gemini 2.0 Flash LLM via ADK
  - Two tools: `extract_mentions` and `analyze_sentiment_context`
  - Intelligent sentiment analysis with context understanding
- **Capabilities**: Understands sarcasm, irony, negation, indirect references
- **Framework**: Google ADK (Agent Development Kit) for native GCP integration

#### `src/tools/` - Workflow Tools Directory

**`src/tools/__init__.py`**
- Package initialization file
- Exports all tools for easy importing

**`src/tools/download_transcribe.py`**
- **Tool**: `download_transcribe_audio`
- **Purpose**: Downloads YouTube video, extracts audio, uploads to GCS (mandatory), logs metadata to Firestore, transcribes with Whisper-1
- **Functions**:
  - `download_youtube_audio()` - Downloads audio and extracts channel metadata
  - `upload_to_gcs()` - Uploads audio file to GCS
- **Firestore Operations**: Uses `add_audio_metadata()` from `firestore_operations.py` to log metadata
- **Returns**: JSON string of word segments with timestamps

**`src/tools/transcribe.py`**
- **Tool**: `transcribe_audio_whisper`
- **Purpose**: Transcribes audio files using OpenAI Whisper-1 API with word-level timestamps
- **Returns**: List of word segments with timestamps

**`src/tools/sentiment_analysis.py`**
- **Tool**: `analyze_sentiment_for_person_tool`
- **Purpose**: Wrapper that calls the dedicated sentiment analysis agent
- **Returns**: JSON string containing sentiment analysis report

**`src/tools/firestore_operations.py`**
- **Purpose**: Centralized module for all Firestore database operations
- **Generic CRUD Operations**:
  - `add_document()` - Add document to any collection
  - `get_document()` - Retrieve document by ID
  - `update_document()` - Update document fields
  - `delete_document()` - Delete document by ID
  - `query_collection()` - Query collection with filters, ordering, and limits
- **Collection-Specific Operations**:
  - `add_audio_metadata()` - Add audio metadata to `youtube_audio_files`
  - `add_sentiment_report()` - Add sentiment report to `youtube_sentiment_reports`
  - `log_analysis_report()` - Convenience wrapper that logs sentiment report and returns formatted message
  - `get_audio_metadata_by_url()` - Get audio metadata by YouTube URL
  - `get_sentiment_report_by_url()` - Get sentiment report by YouTube URL
  - `get_audio_files_by_channel()` - Get all audio files for a channel
  - `get_sentiment_reports_by_person()` - Get all reports for a target person
  - `delete_audio_metadata()` - Delete audio metadata document
  - `delete_sentiment_report()` - Delete sentiment report document

**Note**: All Firestore operations are centralized in `firestore_operations.py`. This includes both low-level CRUD operations and high-level convenience functions.

#### `src/trigger_functions/main.py`
- **Purpose**: Cloud Function that handles YouTube WebSub notifications
- **Functions**:
  - `handle_youtube_notification(request)`: Main entry point
    - Handles GET requests (WebSub verification challenge)
    - Handles POST requests (new video notifications)
    - Parses XML to extract YouTube video URL
    - Calls Cloud Run agent service with authenticated request
- **Authentication**: Uses Google Auth to get ID token for Cloud Run service
- **Deployment**: Cloud Function (2nd gen, HTTP trigger)

#### `src/trigger_functions/requirements.txt`
- **Purpose**: Dependencies for Cloud Function
- **Libraries**:
  - `requests` - HTTP client
  - `google-auth` - Google Cloud authentication
  - `google-auth-oauthlib` - OAuth2 support

### CI/CD (`.github/workflows/`)

#### `.github/workflows/deploy.yaml`
- **Purpose**: GitHub Actions workflow for automated deployment
- **Triggers**: Push to `main` branch or manual workflow dispatch
- **Steps**:
  1. Authenticate to GCP using Workload Identity Federation
  2. Build and push Docker image to GCR
  3. Deploy Cloud Run agent service
  4. Deploy Cloud Function trigger
  5. Output trigger URL for WebSub subscription
- **Environment Variables**: Configured at top of file (PROJECT_ID, GCS_BUCKET_NAME, etc.)

## Architecture Flow

```
YouTube Channel
    ↓ (New video posted)
YouTube WebSub Hub
    ↓ (POST notification)
Cloud Function (trigger_functions/main.py)
    ↓ (Authenticated HTTP request)
Cloud Run Service (main.py)
    ↓ (Workflow execution)
Main Orchestrator:
    ├─→ Download Audio (download_transcribe.py)
    ├─→ Upload to GCS (download_transcribe.py)
    ├─→ Log Audio Metadata to Firestore (download_transcribe.py → youtube_audio_files)
    ├─→ Transcribe Audio (transcribe.py)
    ├─→ Sentiment Analysis Agent (sentiment_agent.py)
    └─→ Log Analysis Report to Firestore (firestore_operations.py → youtube_sentiment_reports)
    ↓
Firestore Database:
    ├─→ youtube_audio_files collection (audio metadata)
    └─→ youtube_sentiment_reports collection (sentiment analysis)
```

## Key Technologies

- **LLM**: Google Vertex AI (Gemini 2.0 Flash)
- **Agent Framework**: Google ADK (Agent Development Kit)
- **Cloud Services**: Cloud Run, Cloud Functions, Cloud Storage, Firestore
- **Transcription**: OpenAI Whisper-1 API
- **Sentiment Analysis**: LLM-powered (Gemini via ADK)
- **Video Processing**: yt-dlp, ffmpeg
- **Web Framework**: Flask, Gunicorn
- **CI/CD**: GitHub Actions
- **Authentication**: Workload Identity Federation, Google Auth

## Environment Variables

### Cloud Run Service (`main.py`)
- `GCS_BUCKET_NAME` - Google Cloud Storage bucket for audio files (required)
- `TARGET_PERSON` - Default target person for sentiment analysis
- `PROJECT_ID` - GCP project ID
- `REGION` - GCP region
- `OPENAI_API_KEY` - OpenAI API key for Whisper-1 transcription (required)
- `PORT` - Server port (default: 8080)

### Cloud Function (`trigger_functions/main.py`)
- `AGENT_SERVICE_URL` - URL of the Cloud Run agent service
- `TARGET_PERSON` - Target person for sentiment analysis

## Data Flow

1. **Input**: YouTube video URL + Target person name
2. **Processing**: 
   - Download video → Extract audio
   - Upload audio file to GCS (mandatory)
   - Log audio metadata to Firestore (`youtube_audio_files` collection)
   - Transcribe audio with Whisper-1 → Get word-level timestamps and full text
   - Update Firestore document with transcribed text
   - Find mentions of target person → Analyze sentiment with LLM
   - Generate analysis report
3. **Output**: Two Firestore documents:
   
   **Audio Metadata (`youtube_audio_files` collection)**:
   - `channel_id` - YouTube channel ID
   - `youtube_url` - Original YouTube video URL
   - `target_person` - Target person name
   - `audio_file_name` - GCS path to audio file
   - `timestamp` - Processing timestamp
   - `created_at` - Document creation timestamp
   - `transcribed_text` - Full transcribed text from the audio (updated after transcription)
   - `transcription_status` - Status of transcription ("pending" or "completed")
   - `transcription_updated_at` - Timestamp when transcription was completed
   
   **Sentiment Analysis Report (`youtube_sentiment_reports` collection)**:
   - `analysis_date` - Analysis timestamp
   - `youtube_url` - Original YouTube video URL
   - `target_person` - Target person name
   - `average_score` - Average sentiment score (-1.0 to 1.0)
   - `total_mentions` - Number of mentions found
   - `mentions` - Array of mention details with timestamps, sentiment scores, context, and reasoning

