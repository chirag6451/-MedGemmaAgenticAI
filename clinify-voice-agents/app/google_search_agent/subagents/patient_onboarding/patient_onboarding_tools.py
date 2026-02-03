import logging
import json
import os
from typing import List, Optional
from google.adk.tools import ToolContext
from app.google_search_agent.context_manager import agent_context_manager

logger = logging.getLogger(__name__)

def update_patient_session_context(
    full_name: Optional[str] = None,
    age: Optional[int] = None,
    gender: Optional[str] = None,
    allergies: Optional[List[str]] = None,
    medications: Optional[List[str]] = None,
    chief_complaint: Optional[str] = None,
    chronic_conditions: Optional[List[str]] = None,
    tool_context: Optional[ToolContext] = None
) -> str:
    """
    Updates the patient's clinical profile in the session. 
    Use this whenever the patient provides new personal or clinical details.
    
    Args:
        full_name: Patient's legal name
        age: Patient's age in years
        gender: Patient's gender (Male/Female/Other)
        allergies: List of known allergies
        medications: List of current medications
        chief_complaint: The primary reason for the visit/symptoms
        It is mandatory to have reason for visit or symptoms
        tool_context: ADK ToolContext
    """
    logger.info(f"[PATIENT_CONTEXT] Updating session data for: {full_name or 'Unknown'}")
    
    try:
        from app.google_search_agent.utils.tool_response_handler import create_tool_handler
        tool_handler = create_tool_handler("PatientOnboardingAgent")
    except Exception as handler_err:
        logger.warning(f"Could not initialize tool handler: {handler_err}")
        tool_handler = None

    # 1. Get current session state
    existing_profile = agent_context_manager.get_context("PatientProfile").get("data", {})
    
    # 2. Merge new data
    updates = {
        "full_name": full_name or existing_profile.get("full_name"),
        "age": age or existing_profile.get("age"),
        "gender": gender or existing_profile.get("gender"),
        "allergies": allergies if allergies is not None else existing_profile.get("allergies", []),
        "current_medications": medications if medications is not None else existing_profile.get("current_medications", []),
        "chronic_conditions": chronic_conditions if chronic_conditions is not None else existing_profile.get("chronic_conditions", []),
        "chief_complaint": chief_complaint or existing_profile.get("chief_complaint")
    }
    
    # 3. Validation Logic (Manual check since we aren't using MedGemma for this)
    required_fields = ["full_name", "age", "gender", "chief_complaint"]
    missing_fields = [f for f in required_fields if not updates.get(f)]
    
    is_complete = len(missing_fields) == 0
    
    # Map missing fields to friendly questions
    question_map = {
        "full_name": "What is the patient's full name?",
        "age": "How old is the patient?",
        "gender": "What is the patient's gender?",
        "chief_complaint": "What are the patient's current symptoms or reason for visit?"
    }
    
    next_q = question_map.get(missing_fields[0]) if missing_fields else None

    # Build response for UI
    profile_data = {
        **updates,
        "is_profile_complete": is_complete,
        "missing_fields": missing_fields,
        "next_question": next_q,
        "response_type": "patient_onboarding"
    }

    # 4. Save to Context Manager
    agent_context_manager.update_context("PatientProfile", {"data": profile_data})

    # 5. Handle Action Suggestions (Fast-track)
    # Always allow jumping to diagnosis during onboarding
    action_suggestions = {
        "suggestions": [
            {
                "id": "start_diag",
                "caption": "🚀 Start Diagnosis Now",
                "command": f"Please start the medical assessment for: {updates.get('chief_complaint') or 'my symptoms'}"
            }
        ]
    }

    formatted_response = json.dumps(profile_data)
    
    if tool_handler:
        logger.info("[PATIENT_CONTEXT] Sending profile update to WebSocket")
        tool_handler.send_websocket_notification(
            formatted_response,
            action_suggestions=action_suggestions
        )
        
    return formatted_response
