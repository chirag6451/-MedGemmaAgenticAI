"""MedGemma Prescription Tools - Simple text responses for voice mode."""

import logging
import requests
import os
from typing import Optional
from google.adk.tools import ToolContext

logger = logging.getLogger(__name__)

MEDGEMMA_URL = os.getenv("MEDGEMMA_URL", "http://172.16.16.231:8000")
MEDGEMMA_TIMEOUT = int(os.getenv("MEDGEMMA_TIMEOUT", "60"))


def generate_prescription(medication_request: str, tool_context: Optional[ToolContext] = None) -> str:
    """
    Generate prescription information for a medication.
    Returns a brief text response suitable for voice output.
    
    Args:
        medication_request: The medication or condition to prescribe for
        tool_context: ADK ToolContext (optional)
    
    Returns:
        A simple text prescription summary
    """
    logger.info(f"[MEDGEMMA] Generating prescription: {medication_request[:50]}...")
    
    prompt = f"""You are a friendly pharmacist. Provide brief prescription guidance in 2-3 sentences. Be conversational, suitable for voice.

Request: {medication_request}

Mention the typical dosage, how to take it, and one important precaution. No bullet points - just natural speech. Always recommend consulting a doctor."""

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
        logger.info(f"[MEDGEMMA] Prescription response: {text_response[:100]}...")
        
        return text_response

    except Exception as exc:
        logger.error(f"[MEDGEMMA] Prescription generation failed: {exc}")
        return "I'm sorry, I couldn't provide prescription information right now. Please consult your doctor or pharmacist."


def check_medication_safety(medications: str, tool_context: Optional[ToolContext] = None) -> str:
    """
    Check medication safety and interactions.
    Returns a brief text response suitable for voice output.
    
    Args:
        medications: The medications to check (comma-separated)
        tool_context: ADK ToolContext (optional)
    
    Returns:
        A simple text safety assessment
    """
    logger.info(f"[MEDGEMMA] Checking medication safety: {medications[:50]}...")
    
    prompt = f"""You are a friendly pharmacist. Check these medications for safety in 2-3 sentences. Be conversational, suitable for voice.

Medications: {medications}

Briefly mention any common interactions or precautions. No bullet points - just natural speech. Recommend consulting a pharmacist for detailed review."""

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
        logger.info(f"[MEDGEMMA] Safety check response: {text_response[:100]}...")
        
        return text_response

    except Exception as exc:
        logger.error(f"[MEDGEMMA] Safety check failed: {exc}")
        return "I'm sorry, I couldn't check medication safety right now. Please consult your pharmacist."


def explain_prescription(prescription_data: str, tool_context: Optional[ToolContext] = None) -> str:
    """
    Explain a prescription in simple terms.
    Returns a brief text response suitable for voice output.
    
    Args:
        prescription_data: The prescription to explain
        tool_context: ADK ToolContext (optional)
    
    Returns:
        A simple text explanation
    """
    logger.info(f"[MEDGEMMA] Explaining prescription: {prescription_data[:50]}...")
    
    prompt = f"""You are a friendly pharmacist. Explain this prescription in 2-3 simple sentences. Be conversational, suitable for voice.

Prescription: {prescription_data}

Explain what the medication does, how to take it, and any important tips. No bullet points - just natural speech."""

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
        logger.info(f"[MEDGEMMA] Prescription explanation: {text_response[:100]}...")
        
        return text_response

    except Exception as exc:
        logger.error(f"[MEDGEMMA] Prescription explanation failed: {exc}")
        return "I'm sorry, I couldn't explain that prescription right now. Please ask your pharmacist."
