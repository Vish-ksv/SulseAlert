# Setup Guide: Workload Identity Federation for GitHub Actions

This guide helps you set up Workload Identity Federation to allow GitHub Actions to authenticate with Google Cloud Platform.

## Prerequisites

Before starting, ensure you have:
- A Google Cloud Project with billing enabled
- `gcloud` CLI installed and authenticated
- The following APIs enabled:
  - Cloud Run Admin API
  - Cloud Functions Admin API
  - Cloud Build API
  - Storage Admin API
  - Service Usage API

## Step-by-Step Setup

### 1. Set Environment Variables

Replace the placeholders with your actual values. You can also reference `.env.example` for all available variables:

```bash
export PROJECT_ID="your-gcp-project-id"
export REPO_OWNER="your-github-username"
export REPO_NAME="SulseAlertAgent"
```

**Note:** These variables are used for the setup process. For local development, see `.env.example` in the repository root.

### 2. Enable Required APIs

```bash
gcloud services enable \
    cloudbuild.googleapis.com \
    run.googleapis.com \
    cloudfunctions.googleapis.com \
    storage-component.googleapis.com \
    serviceusage.googleapis.com \
    --project=$PROJECT_ID
```

### 3. Create Service Account

```bash
gcloud iam service-accounts create github-actions-deployer \
    --display-name="GitHub Actions Deployer" \
    --project=$PROJECT_ID
```

### 4. Grant Required Permissions

```bash
gcloud projects add-iam-policy-binding $PROJECT_ID \
    --member="serviceAccount:github-actions-deployer@${PROJECT_ID}.iam.gserviceaccount.com" \
    --role="roles/run.admin"

gcloud projects add-iam-policy-binding $PROJECT_ID \
    --member="serviceAccount:github-actions-deployer@${PROJECT_ID}.iam.gserviceaccount.com" \
    --role="roles/cloudfunctions.admin"

gcloud projects add-iam-policy-binding $PROJECT_ID \
    --member="serviceAccount:github-actions-deployer@${PROJECT_ID}.iam.gserviceaccount.com" \
    --role="roles/storage.admin"

gcloud projects add-iam-policy-binding $PROJECT_ID \
    --member="serviceAccount:github-actions-deployer@${PROJECT_ID}.iam.gserviceaccount.com" \
    --role="roles/iam.serviceAccountUser"

gcloud projects add-iam-policy-binding $PROJECT_ID \
    --member="serviceAccount:github-actions-deployer@${PROJECT_ID}.iam.gserviceaccount.com" \
    --role="roles/cloudbuild.builds.editor"
```

### 5. Create Workload Identity Pool

```bash
gcloud iam workload-identity-pools create github-pool \
    --project=$PROJECT_ID \
    --location=global \
    --display-name="GitHub Actions Pool"
```

### 6. Create OIDC Provider for GitHub

**⚠️ IMPORTANT: This is the corrected command with the `--issuer-uri` flag:**

```bash
gcloud iam workload-identity-pools providers create-oidc github-provider \
    --project=$PROJECT_ID \
    --location=global \
    --workload-identity-pool=github-pool \
    --display-name="GitHub Provider" \
    --issuer-uri=https://token.actions.githubusercontent.com \
    --attribute-mapping="google.subject=assertion.sub,attribute.actor=assertion.actor,attribute.repository=assertion.repository" \
    --attribute-condition="assertion.repository=='${REPO_OWNER}/${REPO_NAME}'"
```

### 7. Allow GitHub Actions to Impersonate Service Account

```bash
gcloud iam service-accounts add-iam-policy-binding \
    github-actions-deployer@${PROJECT_ID}.iam.gserviceaccount.com \
    --project=$PROJECT_ID \
    --role="roles/iam.workloadIdentityUser" \
    --member="principalSet://iam.googleapis.com/projects/$(gcloud projects describe $PROJECT_ID --format='value(projectNumber)')/locations/global/workloadIdentityPools/github-pool/attribute.repository/${REPO_OWNER}/${REPO_NAME}"
```

### 8. Verify Setup

```bash
# Verify the pool exists
gcloud iam workload-identity-pools describe github-pool \
    --project=$PROJECT_ID \
    --location=global

# Verify the provider exists
gcloud iam workload-identity-pools providers describe github-provider \
    --project=$PROJECT_ID \
    --location=global \
    --workload-identity-pool=github-pool
```

## Troubleshooting

### Common Errors

1. **`--issuer-uri: Must be specified`**
   - **Solution:** Add `--issuer-uri=https://token.actions.githubusercontent.com` to your command

2. **Permission Denied**
   - **Solution:** Ensure you have `roles/iam.workloadIdentityPoolAdmin` and `roles/iam.serviceAccountAdmin` roles

3. **Repository Mismatch**
   - **Solution:** Verify `REPO_OWNER` and `REPO_NAME` match your GitHub repository exactly (case-sensitive)

## Next Steps

After completing this setup:
1. Update `.github/workflows/deploy.yaml` with your `PROJECT_ID`
2. Configure other environment variables in the workflow file
3. Push to `main` branch to trigger the deployment

