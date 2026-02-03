"""MedGemma Clinical Documentation Tools - Simple text responses for voice mode."""

import logging
import requests
import os
from typing import Optional
from google.adk.tools import ToolContext

logger = logging.getLogger(__name__)

MEDGEMMA_URL = os.getenv("MEDGEMMA_URL", "http://172.16.16.231:8000")
MEDGEMMA_TIMEOUT = int(os.getenv("MEDGEMMA_TIMEOUT", "60"))


def generate_soap_note(conversation_text: str, tool_context: Optional[ToolContext] = None) -> str:
    """
    Generate a brief SOAP note summary from conversation.
    Returns a brief text response suitable for voice output.
    
    Args:
        conversation_text: The conversation or symptoms to summarize
        tool_context: ADK ToolContext (optional)
    
    Returns:
        A simple text SOAP summary
    """
    logger.info(f"[MEDGEMMA] Generating SOAP note: {conversation_text[:50]}...")
    
    prompt = f"""You are a clinical documentation specialist. Create a brief SOAP note summary in 3-4 sentences. Be conversational, suitable for voice.

Conversation: {conversation_text}

Provide a brief summary covering: Subjective (patient's complaint), Objective (findings), Assessment (likely condition), and Plan (next steps). No bullet points - just natural speech."""

    payload = {
        "prompt": prompt,
        "temperature": 0.3,
        "max_tokens": 250,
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
        logger.info(f"[MEDGEMMA] SOAP note response: {text_response[:100]}...")
        
        return text_response

    except Exception as exc:
        logger.error(f"[MEDGEMMA] SOAP note generation failed: {exc}")
        return "I'm sorry, I couldn't generate the clinical summary right now. Please try again."


def generate_clinical_summary(case_context: str, tool_context: Optional[ToolContext] = None) -> str:
    """
    Generate a brief clinical summary.
    Returns a brief text response suitable for voice output.
    
    Args:
        case_context: The case details to summarize
        tool_context: ADK ToolContext (optional)
    
    Returns:
        A simple text clinical summary
    """
    logger.info(f"[MEDGEMMA] Generating clinical summary: {case_context[:50]}...")
    
    prompt = f"""You are a clinical documentation specialist. Summarize this case in 2-3 sentences. Be brief and conversational, suitable for voice.

Case: {case_context}

Provide a concise summary with key findings and recommendations. No bullet points - just natural speech."""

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
        logger.info(f"[MEDGEMMA] Clinical summary response: {text_response[:100]}...")
        
        return text_response

    except Exception as exc:
        logger.error(f"[MEDGEMMA] Clinical summary failed: {exc}")
        return "I'm sorry, I couldn't generate the summary right now. Please try again."
