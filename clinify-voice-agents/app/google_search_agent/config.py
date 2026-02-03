"""Configuration for the ClinifyAI agents."""

import os

# Default model for Live API with native audio support
LlmModel = os.getenv(
    "DEMO_AGENT_MODEL", "gemini-2.5-flash-native-audio-preview-12-2025"
)

# Environment configuration
MEDGEMMA_URL = os.getenv("MEDGEMMA_URL", "http://172.16.16.231:8000")
BACKEND_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:3333")
MEDGEMMA_TIMEOUT = int(os.getenv("MEDGEMMA_TIMEOUT", "60"))
