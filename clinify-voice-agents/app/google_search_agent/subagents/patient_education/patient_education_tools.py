"""MedGemma Patient Education Tools - Simple text responses for voice mode."""

import logging
import os
import requests
from typing import Optional
from google.adk.tools import ToolContext

logger = logging.getLogger(__name__)

MEDGEMMA_URL = os.getenv("MEDGEMMA_URL", "http://172.16.16.231:8000")
MEDGEMMA_TIMEOUT = int(os.getenv("MEDGEMMA_TIMEOUT", "60"))


def explain_diagnosis(diagnosis: str, tool_context: Optional[ToolContext] = None) -> str:
    """
    Explain a medical condition or diagnosis in simple, patient-friendly language.
    Returns a brief text explanation suitable for voice output.
    
    Args:
        diagnosis: The medical condition or diagnosis to explain (e.g., "diabetes", "hypertension", "migraine")
        tool_context: ADK ToolContext (optional)
    
    Returns:
        A simple text explanation of the diagnosis
    """
    logger.info(f"[MEDGEMMA] Explaining diagnosis: {diagnosis}")
    
    prompt = f"""You are a friendly medical educator. Explain this condition in 2-3 simple sentences that a patient can easily understand. Be brief and conversational.

Condition: {diagnosis}

Provide a short, clear explanation suitable for voice conversation. No bullet points or lists - just natural speech."""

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
        
        # Extract text response
        text_response = result.get("response") or result.get("text") or result.get("content") or str(result)
        logger.info(f"[MEDGEMMA] Diagnosis explanation received: {text_response[:100]}...")
        
        return text_response

    except Exception as exc:
        logger.error(f"[MEDGEMMA] Diagnosis explanation failed: {exc}")
        return f"I'm sorry, I couldn't get information about {diagnosis} right now. Please try again or consult a healthcare provider."


def explain_lab_results(lab_data: str, tool_context: Optional[ToolContext] = None) -> str:
    """
    Explain lab results in simple, patient-friendly language.
    Returns a brief text explanation suitable for voice output.
    
    Args:
        lab_data: The lab results to explain (e.g., "HbA1c 7.4%, fasting glucose 140")
        tool_context: ADK ToolContext (optional)
    
    Returns:
        A simple text explanation of the lab results
    """
    logger.info(f"[MEDGEMMA] Explaining lab results: {lab_data}")
    
    prompt = f"""You are a friendly medical educator. Explain these lab results in 2-3 simple sentences. Tell the patient what the numbers mean and if they should be concerned. Be brief and conversational.

Lab Results: {lab_data}

Provide a short, clear explanation suitable for voice conversation. No bullet points or lists - just natural speech."""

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
        
        # Extract text response
        text_response = result.get("response") or result.get("text") or result.get("content") or str(result)
        logger.info(f"[MEDGEMMA] Lab explanation received: {text_response[:100]}...")
        
        return text_response

    except Exception as exc:
        logger.error(f"[MEDGEMMA] Lab explanation failed: {exc}")
        return "I'm sorry, I couldn't analyze those lab results right now. Please try again or consult your healthcare provider for interpretation."


def explain_treatment_plan(treatment: str, tool_context: Optional[ToolContext] = None) -> str:
    """
    Explain a treatment plan in simple, patient-friendly language.
    Returns a brief text explanation suitable for voice output.
    
    Args:
        treatment: The treatment or medication to explain (e.g., "metformin 500mg twice daily")
        tool_context: ADK ToolContext (optional)
    
    Returns:
        A simple text explanation of the treatment
    """
    logger.info(f"[MEDGEMMA] Explaining treatment: {treatment}")
    
    prompt = f"""You are a friendly medical educator. Explain this treatment in 2-3 simple sentences. Tell the patient what it does and any important tips. Be brief and conversational.

Treatment: {treatment}

Provide a short, clear explanation suitable for voice conversation. No bullet points or lists - just natural speech."""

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
        
        # Extract text response
        text_response = result.get("response") or result.get("text") or result.get("content") or str(result)
        logger.info(f"[MEDGEMMA] Treatment explanation received: {text_response[:100]}...")
        
        return text_response

    except Exception as exc:
        logger.error(f"[MEDGEMMA] Treatment explanation failed: {exc}")
        return f"I'm sorry, I couldn't get information about {treatment} right now. Please consult your healthcare provider for guidance."
