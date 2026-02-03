"""MedGemma Specialist Tools - Simple text responses for voice mode."""

import logging
import requests
import os
from typing import Optional
from google.adk.tools import ToolContext

logger = logging.getLogger(__name__)

MEDGEMMA_URL = os.getenv("MEDGEMMA_URL", "http://172.16.16.231:8000")
MEDGEMMA_TIMEOUT = int(os.getenv("MEDGEMMA_TIMEOUT", "60"))

def medical_specialty_query(query: str, specialty: str = "General", tool_context: Optional[ToolContext] = None) -> str:
    """
    Query MedGemma with a specific medical specialty focus.
    Returns a brief text response suitable for voice output.
    
    Args:
        query: The medical question
        specialty: The specialty focus (e.g., 'Cardiology', 'Orthopedics')
        tool_context: ADK ToolContext (optional)
    
    Returns:
        A simple text response from the specialist perspective
    """
    logger.info(f"[MEDGEMMA] Specialty query ({specialty}): {query[:50]}...")
    
    prompt = f"""You are a friendly {specialty} specialist. Answer this question in 2-3 simple sentences. Be brief and conversational, suitable for voice conversation.

Question: {query}

Provide a helpful, clear answer from a {specialty} perspective. No bullet points - just natural speech."""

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
        logger.info(f"[MEDGEMMA] Specialty response: {text_response[:100]}...")
        
        return text_response

    except Exception as exc:
        logger.error(f"[MEDGEMMA] Specialty query failed: {exc}")
        return f"I'm sorry, I couldn't get that {specialty} information right now. Please try again or consult a specialist."


def get_patient_clinical_data(data_type: str, tool_context: Optional[ToolContext] = None) -> str:
    """
    Get patient clinical data summary.
    Returns a brief text response suitable for voice output.
    
    Args:
        data_type: Type of data ('profile', 'labs', 'history')
        tool_context: ADK ToolContext (optional)
    
    Returns:
        A simple text summary
    """
    logger.info(f"[MEDGEMMA] Getting patient {data_type}...")
    return f"Patient {data_type} information is not available in this session. Please provide the relevant details verbally."


def clinical_pattern_analysis(case_summary: str, tool_context: Optional[ToolContext] = None) -> str:
    """
    Analyze clinical patterns to determine specialty routing.
    Returns a brief text response suitable for voice output.
    
    Args:
        case_summary: Summary of the patient's case
        tool_context: ADK ToolContext (optional)
    
    Returns:
        A simple text analysis
    """
    logger.info(f"[MEDGEMMA] Clinical pattern analysis: {case_summary[:50]}...")
    
    prompt = f"""You are a medical triage specialist. Based on this case summary, briefly identify the most relevant medical specialty in 1-2 sentences.

Case: {case_summary}

Provide a brief recommendation. No bullet points - just natural speech."""

    payload = {
        "prompt": prompt,
        "temperature": 0.3,
        "max_tokens": 150,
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
        
        return result.get("response") or result.get("text") or result.get("content") or str(result)

    except Exception as exc:
        logger.error(f"[MEDGEMMA] Pattern analysis failed: {exc}")
        return "I recommend consulting with a general physician for initial assessment."
