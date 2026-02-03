"""MedGemma Doctor Tools - Simple text responses for voice mode."""

import logging
import requests
import os
from typing import Optional
from google.adk.tools import ToolContext

logger = logging.getLogger(__name__)

MEDGEMMA_URL = os.getenv("MEDGEMMA_URL", "http://172.16.16.231:8000")
MEDGEMMA_TIMEOUT = int(os.getenv("MEDGEMMA_TIMEOUT", "60"))


def medical_query(query: str, tool_context: Optional[ToolContext] = None) -> str:
    """
    Answer a medical question using MedGemma.
    Returns a brief text response suitable for voice output.
    
    Args:
        query: The medical question from the user
        tool_context: ADK ToolContext (optional)
    
    Returns:
        A simple text response with medical information
    """
    logger.info(f"[MEDGEMMA] Medical query: {query[:50]}...")
    
    prompt = f"""You are a friendly medical consultant. Answer this question in 2-3 simple sentences. Be brief and conversational, suitable for voice conversation.

Question: {query}

Provide a helpful, concise answer. If it's serious, recommend seeing a doctor. No bullet points - just natural speech."""

    payload = {
        "prompt": prompt,
        "temperature": 0.3,
        "max_tokens": 200,
        "top_p": 0.95,
        "stream": False
    }

    try:
        response = requests.post(
            f"{MEDGEMMA_URL}/chat",
            headers={"accept": "application/json", "Content-Type": "application/json"},
            json=payload,
            timeout=MEDGEMMA_TIMEOUT
        )
        response.raise_for_status()
        result = response.json()
        
        text_response = result.get("response") or result.get("text") or result.get("content") or str(result)
        logger.info(f"[MEDGEMMA] Medical query response: {text_response[:100]}...")
        
        return text_response

    except Exception as exc:
        logger.error(f"[MEDGEMMA] Medical query failed: {exc}")
        return "I'm sorry, I couldn't get that medical information right now. Please try again or consult a healthcare provider."
    