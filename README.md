# SulseAlert Agent: Event-Driven Agentic Workflow

This project implements an event-driven, agentic workflow named **SulseAlert Agent** using **Google Cloud's Generative AI (Gemini)** and **Google ADK (Agent Development Kit)**. Its purpose is to automatically analyze the sentiment towards a target person within new YouTube videos posted by a specified channel.

## Architecture Overview

The system uses a **dedicated sentiment analysis agent** powered by Gemini LLM, orchestrated by a simple sequential workflow. The entire process is **event-driven**, triggered by a new video posting.

| Component | Technology | Role in SulseAlert |
| :--- | :--- | :--- |
| **Event Source** | YouTube WebSub | Pushes notifications for new video URLs |
| **Trigger** | Google Cloud Function | Receives the WebSub notification and initiates the workflow via HTTP |
| **Agent Service** | Cloud Run (Flask) | Main orchestrator that coordinates the workflow |
| **Sentiment Agent** | Google ADK Agent powered by **Gemini 2.0 Flash** | Specialized agent for sentiment analysis with context understanding |
| **Tools** | Python Libraries (yt-dlp, Whisper-1, LLM) | Executes: Download → Upload to GCS → Log Metadata → Transcribe → Analyze → Log Report |
| **Data Persistence** | **Firestore** | Stores audio metadata and sentiment analysis reports |
| **Storage** | **Google Cloud Storage** | Stores audio files for archival |

### Workflow Diagram

```
1. New Video Posted
   ↓
2. YouTube WebSub Hub → Cloud Function (Trigger)
   ↓
3. Cloud Function → Cloud Run Service (Main Orchestrator)
   ↓
4. Main Orchestrator:
   ├─→ Step 1: Download Audio & Upload to GCS
   │   ├─→ Download YouTube video audio
   │   ├─→ Upload audio file to GCS (mandatory)
   │   └─→ Log audio metadata to Firestore (youtube_audio_files collection)
   ├─→ Step 2: Transcribe Audio
   │   └─→ Transcribe with Whisper-1 (word-level timestamps)
   ├─→ Step 3: Sentiment Analysis Agent (Gemini-powered)
   │   ├─→ Extract Mentions
   │   └─→ Analyze Sentiment with Context
   └─→ Step 4: Log Analysis Report to Firestore
   ↓
5. Results saved to Firestore:
   ├─→ Audio metadata (youtube_audio_files collection)
   └─→ Sentiment analysis report (youtube_sentiment_reports collection)
```

## Prerequisites

Before deploying, ensure you have:

1. **Google Cloud Project** with billing enabled
2. **APIs Enabled:**
   - Cloud Run API
   - Cloud Functions API
   - Cloud Build API
   - Cloud Storage API
   - OpenAI Whisper-1 API (for transcription)
   - Vertex AI API
   - Firestore API
3. **Firebase/Firestore** initialized in your project
4. **GitHub Actions Setup:** Workload Identity Federation configured (see [docs/SETUP.md](docs/SETUP.md))
5. **Local Tools:** `gcloud CLI`, `git`, `Docker`, and `ffmpeg` (for local development)

## Quick Start

### 1. Clone Repository

```bash
git clone https://github.com/YOUR_USERNAME/SulseAlertAgent.git
cd SulseAlertAgent
```

### 2. Configure GitHub Actions

**2a. Set GitHub Secret for OpenAI API Key:**
- Go to your repository on GitHub
- Navigate to **Settings** > **Secrets and variables** > **Actions**
- Click **New repository secret**
- Name: `OPENAI_API_KEY`
- Value: Your OpenAI API key
- Click **Add secret**

**2b. Edit `.github/workflows/deploy.yaml` and update the environment variables:**

```yaml
env:
  PROJECT_ID: your-gcp-project-id
  REGION: us-central1
  GCS_BUCKET_NAME: your-gcs-bucket-name
  YOUTUBE_CHANNEL_ID: YOUR_CHANNEL_ID
  TARGET_PERSON: Target-Person-Name
```

**Note:** The workflow automatically uses `OPENAI_API_KEY` from GitHub Secrets (configured in step 2a).

### 3. Set Up Workload Identity Federation

Follow the instructions in [docs/SETUP.md](docs/SETUP.md) to configure Workload Identity Federation for GitHub Actions.

### 4. Deploy

Push to `main` branch to trigger deployment:

```bash
git add .
git commit -m "Initial deployment"
git push origin main
```

Monitor the deployment in the GitHub Actions tab.

### 5. Subscribe to YouTube WebSub

After deployment, get the Trigger Function URL from the GitHub Actions logs and subscribe:

```bash
export CHANNEL_ID="YOUR_CHANNEL_ID"
export TRIGGER_URL="<URL_FROM_GITHUB_ACTIONS_LOG>"

curl -X POST https://pubsubhubbub.appspot.com/subscribe \
    -d "hub.mode=subscribe" \
    -d "hub.topic=https://www.youtube.com/xml/feeds/videos.xml?channel_id=${CHANNEL_ID}" \
    -d "hub.callback=${TRIGGER_URL}" \
    -d "hub.verify=async"
```

See [docs/WEBSUB_SUBSCRIPTION.md](docs/WEBSUB_SUBSCRIPTION.md) for detailed instructions.

## Local Testing

### Prerequisites

**Install ffmpeg (required for yt-dlp audio processing):**

**macOS (using Homebrew):**
```bash
brew install ffmpeg
```

**Linux (Ubuntu/Debian):**
```bash
sudo apt-get update
sudo apt-get install -y ffmpeg
```

**Linux (Fedora/RHEL):**
```bash
sudo dnf install ffmpeg
```

**Windows:**
- Download from https://ffmpeg.org/download.html
- Extract and add to PATH, or use: `choco install ffmpeg` (if using Chocolatey)

**Verify installation:**
```bash
ffmpeg -version
ffprobe -version
```

### Setup

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Create .env file from template
cp .env.example .env
# Edit .env and replace placeholder values with your actual configuration

# Or create .env file manually with your configuration
cat > .env << EOF
# Google Cloud Platform Configuration
PROJECT_ID=your-gcp-project-id
REGION=us-central1
GCS_BUCKET_NAME=your-gcs-bucket-name

# Target Configuration
TARGET_PERSON=Target-Person-Name

# AI Model Configuration
GEMINI_MODEL=gemini-2.0-flash-exp
OPENAI_API_KEY=your-openai-api-key

# Server Configuration
PORT=8080

# GitHub Actions / Deployment Configuration (for Workload Identity Federation setup)
REPO_OWNER=your-github-username
REPO_NAME=SulseAlertAgent
DEPLOYER_SA_ID=github-actions-deployer@\${PROJECT_ID}.iam.gserviceaccount.com

# YouTube Configuration (for deployment workflow)
YOUTUBE_CHANNEL_ID=YOUR_CHANNEL_ID
EOF

# Source .env to load environment variables
source .env

# Authenticate with GCP
gcloud auth application-default login
```

**Note:** The `.env` file is already in `.gitignore` and will not be committed to the repository. Make sure to set your actual values in `.env`.

### Run Locally

**Option 1: Use the run script (Easiest)**
```bash
# Make sure virtual environment is activated
source venv/bin/activate

# Run the application
./run_local.sh
```

**Option 2: Run as a module (Recommended)**
```bash
# From project root directory
python -m src.main
```

**Option 3: Set PYTHONPATH**
```bash
# From project root directory
export PYTHONPATH="${PYTHONPATH}:$(pwd)"
python src/main.py
```

**Option 4: Use gunicorn (Production-like)**
```bash
# From project root directory
gunicorn -b 0.0.0.0:8080 src.main:app
```

**Note:** Always run from the project root directory. The `src` package must be importable from the project root.

### Test Endpoint

```bash
curl -X POST http://localhost:8080/ \
  -H "Content-Type: application/json" \
  -d '{
      "youtube_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
      "target_person": "Rick Astley"
  }'
```

### Health Check

```bash
curl http://localhost:8080/health
```

## Project Structure

```
SulseAlertAgent/
├── .github/
│   └── workflows/
│       └── deploy.yaml          # CI/CD workflow
├── src/
│   ├── main.py                  # Main orchestrator (Flask app)
│   ├── sentiment_agent.py       # Sentiment analysis agent
│   ├── tools/                   # Workflow tools directory
│   │   ├── __init__.py          # Tools package initialization
│   │   ├── download_transcribe.py  # Download, upload to GCS & transcribe tool
│   │   ├── transcribe.py           # Whisper-1 transcription tool
│   │   ├── sentiment_analysis.py   # Sentiment analysis tool
│   │   └── firestore_operations.py # Common Firestore CRUD operations
│   └── trigger_functions/
│       ├── main.py              # Cloud Function handler
│       └── requirements.txt     # Function dependencies
├── Dockerfile                   # Container image
├── requirements.txt             # Python dependencies
├── .env.example                 # Environment variables template
├── README.md                    # This file
└── docs/                        # Documentation
    ├── SETUP.md                 # Setup instructions
    ├── WEBSUB_SUBSCRIPTION.md   # WebSub subscription guide
    ├── CODE_STRUCTURE.md        # Code structure
    └── DEPLOYMENT_CHECKLIST.md  # Deployment checklist
```

## Key Features

- **Dedicated Sentiment Agent**: Uses Google ADK with Gemini LLM for intelligent sentiment analysis
- **Context Understanding**: Analyzes full context, understands sarcasm and irony
- **Event-Driven**: Automatically processes new YouTube videos
- **Audio Archival**: All audio files are uploaded to GCS and metadata logged to Firestore
- **Production Ready**: Error handling, logging, health checks
- **CI/CD**: Automated deployment via GitHub Actions

## Firestore Collections

The system uses two Firestore collections:

1. **`youtube_audio_files`** - Audio file metadata
   - `channel_id` - YouTube channel ID
   - `youtube_url` - Original YouTube video URL
   - `target_person` - Target person name
   - `audio_file_name` - GCS path to audio file
   - `timestamp` - Processing timestamp
   - `created_at` - Document creation timestamp
   - `transcribed_text` - Full transcribed text from the audio (updated after transcription)
   - `transcription_status` - Status of transcription ("pending" or "completed")
   - `transcription_updated_at` - Timestamp when transcription was completed

2. **`youtube_sentiment_reports`** - Sentiment analysis reports
   - `analysis_date` - Analysis timestamp
   - `youtube_url` - Original YouTube video URL
   - `target_person` - Target person name
   - `total_mentions` - Number of mentions found
   - `average_score` - Average sentiment score (-1.0 to 1.0)
   - `mentions` - Array of mention details with timestamps, sentiment scores, and context

## Environment Variables

### Local Development

Create a `.env` file in the project root with your configuration:

```bash
# Create .env file with your values
cat > .env << EOF
PROJECT_ID=your-gcp-project-id
REGION=us-central1
GCS_BUCKET_NAME=your-gcs-bucket-name
TARGET_PERSON=Target-Person-Name
GEMINI_MODEL=gemini-2.0-flash-exp
OPENAI_API_KEY=your-openai-api-key
PORT=8080
EOF

# Then source it to load environment variables
source .env
```

**Note:** 
- The `.env` file is already in `.gitignore` and will not be committed to the repository.
- A `.env.example` template file is provided - copy it to `.env` and fill in your values: `cp .env.example .env`

**Required Variables (Local Development):**
- `PROJECT_ID` - GCP project ID
- `REGION` - GCP region (default: us-central1)
- `GCS_BUCKET_NAME` - Google Cloud Storage bucket for audio files (required for audio storage)
- `TARGET_PERSON` - Default target person for sentiment analysis
- `OPENAI_API_KEY` - OpenAI API key for Whisper-1 transcription

**Optional Variables:**
- `GEMINI_MODEL` - Gemini model name (default: gemini-2.0-flash-exp)
- `PORT` - Server port (default: 8080)

**Deployment/Setup Variables:**
These are used for GitHub Actions Workload Identity Federation setup (see [docs/SETUP.md](docs/SETUP.md)):
- `REPO_OWNER` - Your GitHub username/organization
- `REPO_NAME` - Repository name (default: SulseAlertAgent)
- `DEPLOYER_SA_ID` - Service account ID for GitHub Actions (default: `github-actions-deployer@${PROJECT_ID}.iam.gserviceaccount.com`)
- `YOUTUBE_CHANNEL_ID` - YouTube channel ID to monitor (for deployment workflow)

### Cloud Run Service

The following environment variables are set during deployment:
- `GCS_BUCKET_NAME` - Google Cloud Storage bucket for audio files (required)
- `TARGET_PERSON` - Default target person for sentiment analysis
- `PROJECT_ID` - GCP project ID
- `REGION` - GCP region
- `OPENAI_API_KEY` - OpenAI API key for Whisper-1 transcription (set as secret)

### Cloud Function

- `AGENT_SERVICE_URL` - URL of the Cloud Run service (set automatically during deployment)
- `TARGET_PERSON` - Target person for sentiment analysis

## Monitoring

### View Logs

```bash
# Cloud Run logs
gcloud run services logs read sulsealert-agent --region=us-central1 --limit=50

# Cloud Function logs
gcloud functions logs read sulsealert-websub-trigger --region=us-central1 --limit=50
```

### Health Check

The service exposes a `/health` endpoint for monitoring.

## Troubleshooting

### Deployment Issues

1. **Check GitHub Actions logs** for deployment errors
2. **Verify Workload Identity Federation** is set up correctly
3. **Ensure all APIs are enabled** in your GCP project
4. **Check service account permissions**

### Runtime Issues

1. **Check Cloud Run logs** for errors
2. **Verify environment variables** are set correctly (especially `GCS_BUCKET_NAME` and `OPENAI_API_KEY`)
3. **Check Firestore** is initialized and collections are accessible
4. **Verify GCS bucket** exists, is accessible, and has proper permissions
5. **Check Firestore collections** - Verify `youtube_audio_files` and `youtube_sentiment_reports` collections exist

### Local Development Issues

**Error: "ffprobe and ffmpeg not found"**
- **Solution**: Install ffmpeg on your local machine (see Prerequisites section above)
- **macOS**: `brew install ffmpeg`
- **Linux**: `sudo apt-get install ffmpeg` or `sudo dnf install ffmpeg`
- **Verify**: Run `ffmpeg -version` and `ffprobe -version` to confirm installation

**Error: "ModuleNotFoundError: No module named 'src'"**
- **Solution**: Run from project root using `python -m src.main` or use `./run_local.sh`
- Make sure you're in the project root directory, not inside the `src/` folder

**Error: "OPENAI_API_KEY environment variable not set"**
- **Solution**: Create `.env` file with `OPENAI_API_KEY=your-key` and source it: `source .env`
- Or export it: `export OPENAI_API_KEY=your-key`

**Stop the running server:**
- **Quick command**: `lsof -ti:8080 | xargs kill` (kills process on port 8080)
- **Or**: `kill $(lsof -ti:8080)` (alternative syntax)
- **Or**: Press `Ctrl+C` in the terminal where the server is running

## Documentation

- [docs/SETUP.md](docs/SETUP.md) - Detailed setup instructions
- [docs/WEBSUB_SUBSCRIPTION.md](docs/WEBSUB_SUBSCRIPTION.md) - YouTube WebSub subscription guide
- [docs/CODE_STRUCTURE.md](docs/CODE_STRUCTURE.md) - Code structure documentation
- [docs/DEPLOYMENT_CHECKLIST.md](docs/DEPLOYMENT_CHECKLIST.md) - Deployment checklist
- [docs/ADK_MIGRATION.md](docs/ADK_MIGRATION.md) - Google ADK migration guide

## License

[Add your license here]

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.
