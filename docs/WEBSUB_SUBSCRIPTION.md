# YouTube WebSub Subscription Guide

This guide explains how to subscribe to a YouTube channel's WebSub feed so your Cloud Function gets triggered when new videos are posted.

## Prerequisites

1. **Cloud Function deployed** - Your trigger function must be deployed and accessible via HTTPS
2. **YouTube Channel ID** - The channel you want to monitor
3. **Cloud Function URL** - The HTTPS URL of your deployed Cloud Function

## Step 1: Get Your YouTube Channel ID

### Method 1: From Channel URL
If you have the channel URL, extract the Channel ID:
- Channel URL format: `https://www.youtube.com/channel/UCxxxxxxxxxxxxxxxxxxxxx`
- The Channel ID is the part after `/channel/`

### Method 2: From Channel Handle/Username
If you have a channel handle (e.g., `@channelname`), you can:
1. Visit the channel page
2. View page source (Ctrl+U / Cmd+U)
3. Search for `"channelId"` - you'll find it in the metadata

### Method 3: Using YouTube Data API
```bash
# Using curl (requires API key)
curl "https://www.googleapis.com/youtube/v3/channels?forUsername=CHANNEL_USERNAME&key=YOUR_API_KEY"
```

### Method 4: Online Tools
- Use websites like `commentpicker.com/youtube-channel-id.php`
- Or use browser extensions that show channel IDs

## Step 2: Get Your Cloud Function URL

After deployment, the Cloud Function URL is output in the GitHub Actions log. Look for:
```
Trigger Function URL: https://REGION-PROJECT_ID.cloudfunctions.net/sulsealert-websub-trigger
```

Or retrieve it manually:
```bash
gcloud functions describe sulsealert-websub-trigger \
    --region=us-central1 \
    --format="value(httpsTrigger.url)"
```

## Step 3: Subscribe to YouTube WebSub Hub

Use the following command to subscribe:

```bash
# Set your variables
export CHANNEL_ID="UCxxxxxxxxxxxxxxxxxxxxx"  # Replace with your channel ID
export TRIGGER_URL="https://REGION-PROJECT_ID.cloudfunctions.net/sulsealert-websub-trigger"  # Your Cloud Function URL

# Subscribe to WebSub
curl -X POST https://pubsubhubbub.appspot.com/subscribe \
    -d "hub.mode=subscribe" \
    -d "hub.topic=https://www.youtube.com/xml/feeds/videos.xml?channel_id=${CHANNEL_ID}" \
    -d "hub.callback=${TRIGGER_URL}" \
    -d "hub.verify=async" \
    -d "hub.lease_seconds=2592000"
```

### Parameters Explained

- `hub.mode=subscribe` - Request a subscription
- `hub.topic` - The YouTube RSS feed URL for the channel
- `hub.callback` - Your Cloud Function URL (must be HTTPS)
- `hub.verify=async` - Asynchronous verification (recommended)
- `hub.lease_seconds=2592000` - Subscription duration in seconds (30 days). Optional, defaults to indefinite.

## Step 4: Verification Process

When you subscribe, YouTube will:

1. **Send a GET request** to your Cloud Function with `hub.challenge` parameter
2. **Your function responds** with the challenge value (handled automatically by `handle_youtube_notification`)
3. **YouTube confirms** the subscription is active

### Check Subscription Status

You can verify your subscription is active by checking the Cloud Function logs:

```bash
gcloud functions logs read sulsealert-websub-trigger \
    --region=us-central1 \
    --limit=50
```

Look for:
- `200 OK` responses (verification successful)
- `Agent successfully invoked` messages (when new videos are posted)

## Step 5: Test the Subscription

### Option 1: Wait for a New Video
- The channel posts a new video
- YouTube sends a notification to your Cloud Function
- Your agent processes the video automatically

### Option 2: Manual Test (if you control the channel)
- Upload a test video to the channel
- Check Cloud Function logs to see if it was triggered

### Option 3: Simulate WebSub Notification
You can manually trigger your Cloud Function to test:

```bash
# Get a sample XML from YouTube (replace with actual video URL)
curl -X POST ${TRIGGER_URL} \
    -H "Content-Type: application/xml" \
    --data-binary @sample_websub_notification.xml
```

## Troubleshooting

### Subscription Not Working

1. **Check Cloud Function is accessible:**
   ```bash
   curl ${TRIGGER_URL}
   ```
   Should return a response (even if empty for GET)

2. **Verify HTTPS is enabled:**
   - Cloud Functions must use HTTPS for WebSub
   - Check that your function URL starts with `https://`

3. **Check Function Logs:**
   ```bash
   gcloud functions logs read sulsealert-websub-trigger --region=us-central1
   ```

4. **Verify Channel ID is correct:**
   - Double-check the Channel ID format (starts with `UC`)
   - Ensure the channel exists and has videos

### Common Errors

**Error: "Invalid callback URL"**
- Ensure your Cloud Function URL is publicly accessible
- Check that `allow_unauthenticated: true` is set in deployment

**Error: "Verification failed"**
- Your function must respond to GET requests with the challenge parameter
- Check that `handle_youtube_notification` handles GET requests correctly

**No notifications received:**
- Verify subscription is active (check logs)
- Ensure the channel is posting new videos
- Check that your Cloud Function is deployed and running

## Renewing Subscription

WebSub subscriptions may expire. To renew:

```bash
# Re-subscribe (same command as initial subscription)
curl -X POST https://pubsubhubbub.appspot.com/subscribe \
    -d "hub.mode=subscribe" \
    -d "hub.topic=https://www.youtube.com/xml/feeds/videos.xml?channel_id=${CHANNEL_ID}" \
    -d "hub.callback=${TRIGGER_URL}" \
    -d "hub.verify=async" \
    -d "hub.lease_seconds=2592000"
```

## Unsubscribing

To unsubscribe from a channel:

```bash
curl -X POST https://pubsubhubbub.appspot.com/subscribe \
    -d "hub.mode=unsubscribe" \
    -d "hub.topic=https://www.youtube.com/xml/feeds/videos.xml?channel_id=${CHANNEL_ID}" \
    -d "hub.callback=${TRIGGER_URL}"
```

## Example: Complete Subscription Script

```bash
#!/bin/bash

# Configuration
PROJECT_ID="your-gcp-project-id"
REGION="us-central1"
FUNCTION_NAME="sulsealert-websub-trigger"
CHANNEL_ID="UCxxxxxxxxxxxxxxxxxxxxx"

# Get Cloud Function URL
TRIGGER_URL=$(gcloud functions describe ${FUNCTION_NAME} \
    --region=${REGION} \
    --format="value(httpsTrigger.url)")

echo "Cloud Function URL: ${TRIGGER_URL}"

# Subscribe to WebSub
echo "Subscribing to YouTube channel ${CHANNEL_ID}..."
curl -X POST https://pubsubhubbub.appspot.com/subscribe \
    -d "hub.mode=subscribe" \
    -d "hub.topic=https://www.youtube.com/xml/feeds/videos.xml?channel_id=${CHANNEL_ID}" \
    -d "hub.callback=${TRIGGER_URL}" \
    -d "hub.verify=async" \
    -d "hub.lease_seconds=2592000"

echo ""
echo "Subscription request sent. Check Cloud Function logs to verify."
```

## Monitoring

To monitor your WebSub subscriptions:

1. **Cloud Function Logs:**
   ```bash
   gcloud functions logs read ${FUNCTION_NAME} --region=${REGION} --follow
   ```

2. **Cloud Run Logs (Agent Service):**
   ```bash
   gcloud run services logs read sulsealert-agent --region=${REGION} --follow
   ```

3. **Firestore:**
   - Check the `youtube_sentiment_reports` collection for new analysis reports

## Notes

- **WebSub Hub**: YouTube uses `pubsubhubbub.appspot.com` as their WebSub hub
- **Verification**: Your function must respond to GET requests for verification
- **Rate Limits**: YouTube may rate limit notifications if your function fails repeatedly
- **HTTPS Required**: WebSub requires HTTPS endpoints (Cloud Functions provide this automatically)

