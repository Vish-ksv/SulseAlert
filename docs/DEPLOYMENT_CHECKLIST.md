# Deployment Checklist

Use this checklist to ensure everything is configured correctly before deploying.

## Pre-Deployment

### 1. Google Cloud Setup
- [ ] GCP Project created with billing enabled
- [ ] Required APIs enabled:
  - [ ] Cloud Run API
  - [ ] Cloud Functions API
  - [ ] Cloud Build API
  - [ ] Cloud Storage API
  - [ ] Cloud Speech-to-Text API
  - [ ] Vertex AI API
  - [ ] Firestore API
- [ ] GCS Bucket created for audio files
- [ ] Firestore database initialized

### 2. GitHub Actions Setup
- [ ] Workload Identity Federation configured (see [SETUP.md](SETUP.md))
- [ ] Service account created: `github-actions-deployer@<PROJECT_ID>.iam.gserviceaccount.com`
- [ ] Service account has required permissions:
  - [ ] Cloud Run Admin
  - [ ] Cloud Functions Admin
  - [ ] Storage Admin
  - [ ] Service Account User
  - [ ] Cloud Build Editor

### 3. Configuration
- [ ] Edit `.github/workflows/deploy.yaml`:
  - [ ] `PROJECT_ID` set to your GCP project ID
  - [ ] `GCS_BUCKET_NAME` set to your bucket name
  - [ ] `YOUTUBE_CHANNEL_ID` set to target channel
  - [ ] `TARGET_PERSON` set to target person name
  - [ ] `REGION` set to your preferred region

### 4. Code Review
- [ ] All files committed to repository
- [ ] No hardcoded credentials or secrets
- [ ] Environment variables properly configured

## Deployment

### 5. Deploy
- [ ] Push to `main` branch
- [ ] Monitor GitHub Actions workflow
- [ ] Verify Cloud Run service deployed successfully
- [ ] Verify Cloud Function deployed successfully

### 6. Post-Deployment

- [ ] Get Trigger Function URL from GitHub Actions logs
- [ ] Subscribe to YouTube WebSub (see [WEBSUB_SUBSCRIPTION.md](WEBSUB_SUBSCRIPTION.md))
- [ ] Test health endpoint: `curl <CLOUD_RUN_URL>/health`
- [ ] Verify logs are appearing in Cloud Logging

## Verification

### 7. Testing
- [ ] Upload a test video to the YouTube channel
- [ ] Verify WebSub notification received
- [ ] Check Cloud Function logs for trigger
- [ ] Check Cloud Run logs for processing
- [ ] Verify Firestore document created

### 8. Monitoring
- [ ] Set up Cloud Monitoring alerts (optional)
- [ ] Monitor Cloud Run service metrics
- [ ] Monitor Cloud Function metrics
- [ ] Check Firestore for analysis reports

## Troubleshooting

If deployment fails:

1. **Check GitHub Actions logs** for specific errors
2. **Verify Workload Identity Federation** setup
3. **Check API enablement** in GCP Console
4. **Verify service account permissions**
5. **Check Cloud Build logs** for Docker build issues

## Common Issues

### Issue: Workload Identity Federation Error
**Solution**: Verify the provider ID matches exactly in both SETUP.md and deploy.yaml

### Issue: Cloud Run Deployment Fails
**Solution**: Check Dockerfile and ensure all dependencies are in requirements.txt

### Issue: Cloud Function Deployment Fails
**Solution**: Verify source path is `src/trigger_functions` (plural)

### Issue: Authentication Errors
**Solution**: Verify service account has correct IAM roles

## Support

For detailed setup instructions, see:
- [SETUP.md](SETUP.md) - Workload Identity Federation setup
- [WEBSUB_SUBSCRIPTION.md](WEBSUB_SUBSCRIPTION.md) - YouTube subscription guide
- [README.md](../README.md) - General documentation

