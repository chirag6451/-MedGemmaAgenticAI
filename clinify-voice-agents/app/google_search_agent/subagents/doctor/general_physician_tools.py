"""MedGemma General Physician Tools - Simple text responses for voice mode."""

import logging
import requests
import os
from typing import Optional
from google.adk.tools import ToolContext

logger = logging.getLogger(__name__)

MEDGEMMA_URL = os.getenv("MEDGEMMA_URL", "http://172.16.16.231:8000")
MEDGEMMA_TIMEOUT = int(os.getenv("MEDGEMMA_TIMEOUT", "60"))


def general_physician_assessment(symptoms: str, tool_context: Optional[ToolContext] = None) -> str:
    """
    Perform a general physician assessment for symptoms.
    Returns a brief text response suitable for voice output.
    
    Args:
        symptoms: The symptoms described by the patient (e.g., 'chest pain', 'headache', 'fever')
        tool_context: ADK ToolContext (optional)
    
    Returns:
        A simple text assessment with recommendations
    """
    logger.info(f"[MEDGEMMA] Physician assessment: {symptoms[:50]}...")
    
    prompt = f"""You are a friendly general physician. Assess these symptoms in 2-3 simple sentences. Be brief and conversational, suitable for voice conversation.

Symptoms: {symptoms}

Provide a brief assessment, mention if it could be serious, and give one key recommendation. No bullet points - just natural speech."""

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
        logger.info(f"[MEDGEMMA] Physician assessment response: {text_response[:100]}...")
        
        return text_response

    except Exception as exc:
        logger.error(f"[MEDGEMMA] Physician assessment failed: {exc}")
        return "I'm sorry, I couldn't assess those symptoms right now. If you're experiencing severe symptoms, please seek medical attention."
