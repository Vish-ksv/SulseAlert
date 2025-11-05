import os
import json
import requests
import xml.etree.ElementTree as ET
from google.auth import default as google_auth_default
from google.auth.transport.requests import Request as GoogleAuthRequest

# Configuration
AGENT_SERVICE_URL = os.environ.get("AGENT_SERVICE_URL")
TARGET_PERSON = os.environ.get("TARGET_PERSON")
# TRIGGER_SERVICE_ACCOUNT is implicitly used by google.auth.default()

# --- Authentication Function ---
def get_authenticated_request(url, payload):
    """
    Generates an authenticated request using the Function's Service Account
    to call the Cloud Run Service.
    """
    # 1. Get credentials and create the request object
    credentials, project = google_auth_default()
    auth_request = GoogleAuthRequest()

    # 2. Fetch the ID token for the target Cloud Run URL
    credentials.refresh(auth_request)
    id_token = credentials.token

    # 3. Perform the authenticated POST request
    headers = {
        'Authorization': f'Bearer {id_token}',
        'Content-Type': 'application/json'
    }
    return requests.post(url, headers=headers, json=payload)


# --- WebSub Validation and Event Handling ---
def handle_youtube_notification(request):
    # 1. Handle WebSub Verification (GET)
    if request.method == 'GET':
        challenge = request.args.get('hub.challenge')
        return challenge or '', 200

    # 2. Handle New Video Notification (POST)
    if request.method == 'POST':
        # Parse XML to get the new video URL
        try:
            root = ET.fromstring(request.data)
        except Exception:
            return "Invalid XML received", 400
            
        namespace = {'atom': 'http://www.w3.org/2005/Atom'}
        link_element = root.find(".//atom:link[@rel='alternate']", namespace)
        
        if link_element is not None:
            new_youtube_url = link_element.attrib.get('href')
            
            # 3. Construct the payload for the Cloud Run Agent
            payload = {
                "youtube_url": new_youtube_url,
                "target_person": TARGET_PERSON,
            }
            
            # 4. Call the authenticated Cloud Run Agent Service
            try:
                response = get_authenticated_request(AGENT_SERVICE_URL, payload)
            except Exception as e:
                # Log the error but return 200 to WebSub to prevent continuous retries
                print(f"Authentication/Request Error: {e}")
                return f"Internal Agent Error: {e}", 500

            if response.status_code == 200:
                print(f"Agent successfully invoked for {new_youtube_url}. Agent response: {response.text}")
                return "Agent started successfully.", 200
            else:
                print(f"Agent failed to execute: {response.status_code} - {response.text}")
                return f"Agent execution failed: {response.status_code}", 500
        
        return "No valid video URL found in notification", 200