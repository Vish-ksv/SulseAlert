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
│   ├── agent_tools_with_sentiment_agent.py  # Tools wrapper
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

#### `src/agent_tools_with_sentiment_agent.py`
- **Purpose**: Wraps tools for the main workflow
- **Tools**:
  1. **`download_transcribe_audio`**: Downloads YouTube video, extracts audio, uploads to GCS, transcribes with Speech-to-Text
  2. **`analyze_sentiment_for_person_tool`**: Calls the sentiment agent
  3. **`log_analysis_report`**: Saves final analysis report to Firestore collection `youtube_sentiment_reports`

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
    ├─→ Download & Transcribe (agent_tools_with_sentiment_agent.py)
    ├─→ Sentiment Analysis Agent (sentiment_agent.py)
    └─→ Log to Firestore (agent_tools_with_sentiment_agent.py)
    ↓
Firestore Database (youtube_sentiment_reports collection)
```

## Key Technologies

- **LLM**: Google Vertex AI (Gemini 2.0 Flash)
- **Agent Framework**: Google ADK (Agent Development Kit)
- **Cloud Services**: Cloud Run, Cloud Functions, Cloud Storage, Cloud Speech-to-Text, Firestore
- **Sentiment Analysis**: LLM-powered (Gemini via ADK)
- **Video Processing**: yt-dlp, ffmpeg
- **Web Framework**: Flask, Gunicorn
- **CI/CD**: GitHub Actions
- **Authentication**: Workload Identity Federation, Google Auth

## Environment Variables

### Cloud Run Service (`main.py`)
- `GCS_BUCKET_NAME` - Google Cloud Storage bucket for audio files
- `TARGET_PERSON` - Default target person for sentiment analysis
- `PROJECT_ID` - GCP project ID
- `REGION` - GCP region
- `PORT` - Server port (default: 8080)

### Cloud Function (`trigger_functions/main.py`)
- `AGENT_SERVICE_URL` - URL of the Cloud Run agent service
- `TARGET_PERSON` - Target person for sentiment analysis

## Data Flow

1. **Input**: YouTube video URL + Target person name
2. **Processing**: 
   - Download video → Extract audio → Upload to GCS
   - Transcribe audio → Get word-level timestamps
   - Find mentions of target person → Analyze sentiment with LLM
   - Generate analysis report
3. **Output**: Firestore document with:
   - Analysis date
   - Original YouTube URL
   - Target person
   - Average sentiment score
   - Total mentions
   - List of mentions with timestamps, sentiment scores, context, and reasoning

