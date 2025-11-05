# Dockerfile
FROM python:3.10-slim

# Install system dependencies (ffmpeg is necessary for yt-dlp)
# libgomp1 is often required for dependencies using numpy/scipy for performance
RUN apt-get update && apt-get install -y ffmpeg libgomp1 && rm -rf /var/lib/apt/lists/*

# Set up the application
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy source code
COPY src/ /app/src/

# Set the entry point
# The -b 0.0.0.0:$PORT binding is critical for Cloud Run
CMD exec gunicorn -b 0.0.0.0:$PORT src.agent_orchestrator:app