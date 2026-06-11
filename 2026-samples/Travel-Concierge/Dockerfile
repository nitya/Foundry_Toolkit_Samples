# Dockerfile — Travel Concierge hosted agent
# ==============================================================================
# Builds the container Foundry runs for the deployed hosted agent.
#
# IMPORTANT: Foundry hosted agents run on Linux AMD64. When building locally on
# Apple Silicon / ARM, you MUST build for the right platform:
#
#     docker build --platform linux/amd64 -t travel-concierge .
#
# The hosting adapter (started by `python app.py` with no flags) listens on
# port 8088 and speaks the OpenAI-compatible /responses protocol.
# ==============================================================================
FROM python:3.12-slim

WORKDIR /app

# Install dependencies first for better layer caching.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source and data.
COPY app.py .
COPY src/ ./src/
COPY data/ ./data/

# The adapter's default port.
EXPOSE 8088

# Default (no-flags) entrypoint = HTTP server via the Foundry hosting adapter.
CMD ["python", "app.py"]
