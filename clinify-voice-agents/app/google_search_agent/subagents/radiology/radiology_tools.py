"""MedGemma Radiology Tools - Simple text responses for voice mode."""

import logging
import os
import io
import base64
import requests
from typing import Optional
from google.adk.tools import ToolContext

logger = logging.getLogger(__name__)

MEDGEMMA_URL = os.getenv("MEDGEMMA_URL", "http://172.16.16.231:8000")
MEDGEMMA_TIMEOUT = int(os.getenv("MEDGEMMA_TIMEOUT", "60"))


def analyze_radiology_image(prompt: str, image_b64: Optional[str] = None, tool_context: Optional[ToolContext] = None) -> str:
    """
    Analyze a radiological image (X-ray, CT, MRI, ultrasound).
    Returns a brief text analysis suitable for voice output.
    
    Args:
        prompt: What to analyze (e.g., "analyze this chest X-ray", "interpret this MRI")
        image_b64: Base64 encoded image data (optional)
        tool_context: ADK ToolContext (optional)
    
    Returns:
        A simple text analysis of the radiological image
    """
    logger.info(f"[MEDGEMMA] Radiology analysis: {prompt[:50]}...")
    
    # If no image provided, use text-based consultation
    if not image_b64:
        return _radiology_text_consult(prompt)
    
    # Prepare image for multipart upload
    try:
        if "base64," in image_b64:
            image_b64 = image_b64.split("base64,")[1]
        
        image_bytes = base64.b64decode(image_b64)
        
        files = {
            'image': ('radiology.jpg', io.BytesIO(image_bytes), 'image/jpeg')
        }
        
        enhanced_prompt = f"""Analyze this radiological image briefly. {prompt}

Provide a 2-3 sentence summary suitable for voice conversation. Mention the imaging type, main findings, and if anything needs attention. No bullet points - just natural speech."""
        
        data = {
            'prompt': enhanced_prompt,
            'temperature': '0.2',
            'max_tokens': '500',
            'top_p': '0.95',
            'stream': 'false'
        }
        
        response = requests.post(
            f"{MEDGEMMA_URL}/chat_with_image",
            files=files,
            data=data,
            timeout=90
        )
        response.raise_for_status()
        result = response.json()
        
        # Extract text response from various possible keys
        text_response = (
            result.get("summary") or 
            result.get("response") or 
            result.get("impression") or 
            result.get("content") or 
            str(result)
        )
        
        logger.info(f"[MEDGEMMA] Radiology analysis response: {text_response[:100]}...")
        return text_response
        
    except Exception as exc:
        logger.error(f"[MEDGEMMA] Radiology analysis failed: {exc}")
        return "I'm sorry, I couldn't analyze that image right now. Please try again or describe what you see."


def _radiology_text_consult(query: str) -> str:
    """Answer radiology questions without an image."""
    prompt = f"""You are a friendly radiologist. Answer this question in 2-3 simple sentences. Be brief and conversational, suitable for voice conversation.

Question: {query}

Provide a helpful, clear answer. No bullet points - just natural speech."""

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
        
        return result.get("response") or result.get("text") or result.get("content") or str(result)

    except Exception as exc:
        logger.error(f"[MEDGEMMA] Radiology text consult failed: {exc}")
        return "I'm sorry, I couldn't answer that radiology question right now. Please try again."


def consult_on_radiology_findings(query: str, tool_context: Optional[ToolContext] = None) -> str:
    """
    Answer questions about radiological findings.
    Returns a brief text response suitable for voice output.
    
    Args:
        query: The question about radiology findings
        tool_context: ADK ToolContext (optional)
    
    Returns:
        A simple text explanation
    """
    logger.info(f"[MEDGEMMA] Radiology consultation: {query[:50]}...")
    
    prompt = f"""You are a friendly radiologist. Answer this question about imaging findings in 2-3 simple sentences. Be brief and conversational, suitable for voice conversation.

Question: {query}

Provide a helpful, clear answer. No bullet points - just natural speech."""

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
        logger.info(f"[MEDGEMMA] Radiology consultation response: {text_response[:100]}...")
        
        return text_response

    except Exception as exc:
        logger.error(f"[MEDGEMMA] Radiology consultation failed: {exc}")
        return "I'm sorry, I couldn't answer that question right now. Please try again or consult a radiologist."
