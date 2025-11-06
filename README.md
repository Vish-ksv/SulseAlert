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
| **Tools** | Python Libraries (yt-dlp, Speech-to-Text, LLM) | Executes: Download → Transcribe → Analyze → Log |
| **Data Persistence** | **Firestore** | Stores the final, structured sentiment alerts (reports) |

### Workflow Diagram

```
1. New Video Posted
   ↓
2. YouTube WebSub Hub → Cloud Function (Trigger)
   ↓
3. Cloud Function → Cloud Run Service (Main Orchestrator)
   ↓
4. Main Orchestrator:
   ├─→ Step 1: Download & Transcribe Audio
   ├─→ Step 2: Sentiment Analysis Agent (Gemini-powered)
   │   ├─→ Extract Mentions
   │   └─→ Analyze Sentiment with Context
   └─→ Step 3: Log to Firestore
   ↓
5. Sentiment Alert saved to Firestore
```

## Prerequisites

Before deploying, ensure you have:

1. **Google Cloud Project** with billing enabled
2. **APIs Enabled:**
   - Cloud Run API
   - Cloud Functions API
   - Cloud Build API
   - Cloud Storage API
   - Cloud Speech-to-Text API
   - Vertex AI API
   - Firestore API
3. **Firebase/Firestore** initialized in your project
4. **GitHub Actions Setup:** Workload Identity Federation configured (see [docs/SETUP.md](docs/SETUP.md))
5. **Local Tools:** `gcloud CLI`, `git`, and `Docker`

## Quick Start

### 1. Clone Repository

```bash
git clone https://github.com/YOUR_USERNAME/SulseAlertAgent.git
cd SulseAlertAgent
```

### 2. Configure GitHub Actions

Edit `.github/workflows/deploy.yaml` and update the environment variables:

```yaml
env:
  PROJECT_ID: your-gcp-project-id
  REGION: us-central1
  GCS_BUCKET_NAME: your-gcs-bucket-name
  YOUTUBE_CHANNEL_ID: YOUR_CHANNEL_ID
  TARGET_PERSON: Target-Person-Name
```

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

### Setup

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set environment variables
export GCS_BUCKET_NAME="your-gcs-bucket-name"
export PROJECT_ID="your-project-id"
export REGION="us-central1"

# Authenticate with GCP
gcloud auth application-default login
```

### Run Locally

```bash
python src/main.py
```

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
│   ├── agent_tools_with_sentiment_agent.py  # Tools wrapper
│   └── trigger_functions/
│       ├── main.py              # Cloud Function handler
│       └── requirements.txt     # Function dependencies
├── Dockerfile                   # Container image
├── requirements.txt             # Python dependencies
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
- **Production Ready**: Error handling, logging, health checks
- **CI/CD**: Automated deployment via GitHub Actions

## Environment Variables

### Cloud Run Service

- `GCS_BUCKET_NAME` - Google Cloud Storage bucket for audio files
- `TARGET_PERSON` - Default target person for sentiment analysis
- `PROJECT_ID` - GCP project ID
- `REGION` - GCP region

### Cloud Function

- `AGENT_SERVICE_URL` - URL of the Cloud Run service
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
2. **Verify environment variables** are set correctly
3. **Check Firestore** is initialized
4. **Verify GCS bucket** exists and is accessible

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
