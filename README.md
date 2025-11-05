# SulseAlert Agent: Event-Driven Agentic Workflow

This project implements an event-driven, agentic workflow named **SulseAlert Agent** using **Google Cloud's Generative AI (Gemini)** and **LangChain**. Its purpose is to automatically analyze the sentiment towards a target person within new YouTube videos posted by a specified channel.

## 1. Architecture Overview (SulseAlert Agent)

The system is a **Single Agent** architecture where a **Gemini LLM** orchestrates four specialized tools to complete a complex task. The entire process is **event-driven**, triggered by a new video posting.

| Component | Technology | Role in SulseAlert |
| :--- | :--- | :--- |
| **Event Source** | YouTube WebSub | Pushes notifications for new video URLs. |
| **Trigger** | Google Cloud Function | Receives the WebSub notification and initiates the Agentic workflow via HTTP. |
| **Agent Engine** | LangChain Agent powered by **Gemini 2.5 Pro** | The **SulseAlert Agent Brain** that decides which tool to call next. Deployed on **Cloud Run**. |
| **Tools (Deployed in Agent)** | Python Libraries (yt-dlp, Speech-to-Text, VADER) | Executes the four core steps: Download $\rightarrow$ Transcribe $\rightarrow$ Analyze $\rightarrow$ Log. |
| **Data Persistence** | **Firestore** | Stores the final, structured sentiment alerts (reports). |

### Workflow Diagram

1.  **New Video Posted**
2.  **WebSub Notification** $\rightarrow$ **Cloud Function (Trigger)**
3.  **Cloud Function** calls **Cloud Run (SulseAlert Agent Service)** with URL/Person.
4.  **Agent (Gemini)** begins the loop:
    *   Calls **Tool 1/2 (Download/Transcribe)**
    *   Calls **Tool 3 (Sentiment Analysis)**
    *   Calls **Tool 4 (Firestore Logger)**
5.  **Final Sentiment Alert** is saved to Firestore.

## 2. Prerequisites & Setup

You must have the following configured before starting:

1.  **Google Cloud Project:** With billing enabled.
2.  **APIs Enabled:** Cloud Run, Cloud Functions, Cloud Build, Cloud Pub/Sub, Cloud Storage, Cloud Speech-to-Text, and **Vertex AI API**.
3.  **Firebase/Firestore:** Initialized in your project.
4.  **GitHub Actions Setup:** A service account (`github-actions-deployer@<PROJECT_ID>.iam.gserviceaccount.com`) granted necessary permissions (Cloud Run Admin, Cloud Functions Admin, Storage Admin, Service Account User) and configured for **Workload Identity Federation**.
5.  **Local Tools:** `gcloud CLI`, `git`, and `Docker`.

## 3. Local Testing (SulseAlert Agent Core)

**(Follow the local testing steps outlined in the previous answer. Ensure you are running `gcloud auth application-default login` before testing locally.)**

## 4. Deployment via CI/CD (GitHub Actions)

The deployment is handled by the GitHub Actions workflow defined in `.github/workflows/deploy.yml`.

### A. Configuration

1.  **Edit `deploy.yml`:** Update the `env` variables at the top of the file with your specific values.

### B. Execution

1.  **Commit and Push:** Commit your changes and push to the `main` branch.
2.  **Monitor:** Go to the "Actions" tab on your GitHub repository to watch the deployment.

### C. Post-Deployment Finalization

Once the CI/CD pipeline completes, retrieve the output `Trigger Function URL` and use it to subscribe to the YouTube WebSub Hub.

```bash
export FEED_URL="https://www.youtube.com/xml/feeds/videos.xml?channel_id=YOUR_CHANNEL_ID"
export TRIGGER_URL="<URL_FROM_GITHUB_ACTIONS_LOG>"

curl -X POST https://pubsubhubbub.appspot.com/subscribe \
    -d "hub.mode=subscribe" \
    -d "hub.topic=$FEED_URL" \
    -d "hub.callback=$TRIGGER_URL" \
    -d "hub.verify=async"