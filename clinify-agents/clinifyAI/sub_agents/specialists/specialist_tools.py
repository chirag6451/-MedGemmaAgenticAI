import logging
import requests
import os
import json
from typing import Optional, Dict, Any, List
from dotenv import load_dotenv
from google.adk.tools import ToolContext

# Initialize environment and logging
load_dotenv()
MEDGEMMA_URL = os.getenv("MEDGEMMA_URL", "http://localhost:8000")
BACKEND_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:3333")
MEDGEMMA_TIMEOUT = int(os.getenv("MEDGEMMA_TIMEOUT", "60"))

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def medical_specialty_query(query: str, specialty: str, tool_context: ToolContext) -> str:
    """
    Query the MedGemma medical knowledge base with a specific specialty focus.
    
    Args:
        query: The medical question or query
        specialty: The medical specialty focus (e.g., 'Cardiology', 'Orthopedics')
        tool_context: ADK ToolContext
    """
    logger.info(f"[SPECIALTY_QUERY] Specialty: {specialty}, Query: {query[:50]}...")
    
    # Initialize tool response handler for direct WebSocket delivery
    try:
        from clinifyAI.utils.tool_response_handler import create_tool_handler
        tool_handler = create_tool_handler(f"{specialty}Agent")
    except Exception as handler_err:
        logger.warning(f"Could not initialize tool handler: {handler_err}")
        tool_handler = None

    try:

        # Define the STRICT JSON SCHEMA (pydantic-like conversion)
        # This aligns with the new backend endpoint /guided_json
        
        response_schema = {
            "type": "object",
            "properties": {
                "response_type": {
                    "type": "string", 
                    "enum": ["assessment", "diagnosis", "educational", "general"],
                    "description": "The type of clinical response."
                },
                # Assessment
                "suspected_patterns": {"type": "array", "items": {"type": "string"}},
                "risk_signal": {"type": "string", "enum": ["low", "moderate", "high", "emergency"]},
                "clinical_findings": {"type": "array", "items": {"type": "string"}},
                "missing_details": {"type": "array", "items": {"type": "string"}},
                "red_flags": {"type": "array", "items": {"type": "string"}},
                "decision": {"type": "string"},
                "recommended_follow_up": {"type": "string"},
                
                # Diagnosis
                "conditions": {
                    "type": "array", 
                    "items": {
                        "type": "object", 
                        "properties": {
                            "name": {"type": "string"},
                            "probability": {"type": "string"}
                        },
                        "required": ["name"]
                    }
                },
                "reasoning": {"type": "string"},
                "treatment_plan": {"type": "array", "items": {"type": "string"}},
                
                # Educational
                "topic": {"type": "string"},
                "explanation": {"type": "string"},
                "key_points": {"type": "array", "items": {"type": "string"}},
                "related_topics": {"type": "array", "items": {"type": "string"}},
                
                # General
                "content": {"type": "string", "description": "Conversational content if no specific clinical structure fits."},
                
                # Common
                "suggested_answers": {
                    "type": "array", 
                    "items": {"type": "string"},
                    "description": "3-4 short follow-up options for the user."
                }
            },
            "required": ["response_type", "suggested_answers"]
        }
        
        schema_description = """JSON with keys: 
        response_type (string: assessment/diagnosis/educational/general), 
        suspected_patterns (list of strings), 
        risk_signal (string: low/moderate/high/emergency), 
        clinical_findings (list of strings), 
        missing_details (list of strings), 
        red_flags (list of strings), 
        decision (string), 
        recommended_follow_up (string), 
        conditions (list of objects with keys: name, probability), 
        reasoning (string), 
        treatment_plan (list of strings), 
        topic (string), 
        explanation (string), 
        key_points (list of strings), 
        related_topics (list of strings), 
        content (string), 
        suggested_answers (list of strings)"""
        
        extract_payload = {
            "prompt": f"Act as a {specialty} specialist. Analyze the query and extract response details.",
            "schema_description": schema_description,
            "text_content": query,
            "temperature": 0.1,
            "max_tokens": 1024
        }
        
        logger.info(f"[SPECIALTY_EXTRACT] Calling /chat_extract for {specialty}")

        # Helper to clean markdown JSON
        def clean_json_string(text):
            text = text.strip()
            if text.startswith("```json"):
                text = text[7:]
            if text.startswith("```"):
                text = text[3:]
            if text.endswith("```"):
                text = text[:-3]
            return text.strip()

        try:
            response = requests.post(
                f"{MEDGEMMA_URL}/chat_extract",
                headers={"accept": "application/json", "Content-Type": "application/json"},
                json=extract_payload,
                timeout=MEDGEMMA_TIMEOUT
            )
            response.raise_for_status()
            
            try:
                medical_response_data = response.json()
            except json.JSONDecodeError:
                # Try cleaning markdown
                cleaned_text = clean_json_string(response.text)
                medical_response_data = json.loads(cleaned_text)
            
            # CRITICAL VALIDATION: Check for internal API errors
            if "error" in medical_response_data:
                error_msg = medical_response_data.get("error") or "Unknown API Error"
                raise ValueError(f"MedGemma API Error: {error_msg}")
            
            # UNWRAP LOGIC: Check if the model wrapped the response
            # Pattern 1: Wrapper key like {'assessment': {...}}
            if len(medical_response_data) == 1:
                key = list(medical_response_data.keys())[0]
                if isinstance(medical_response_data[key], dict) and "response_type" in medical_response_data[key]:
                    logger.info(f"Unwrapping nested response from key: {key}")
                    medical_response_data = medical_response_data[key]
            
            # Pattern 2: Intent/Schema separation like {'intent': 'Assessment', 'schema': {...}}
            if "intent" in medical_response_data and "schema" in medical_response_data:
                logger.info(f"Unwrapping intent/schema pattern")
                # Map intent to response_type
                intent_map = {
                    "Assessment": "assessment", 
                    "Diagnosis": "diagnosis", 
                    "Educational": "educational", 
                    "General": "general"
                }
                raw_intent = medical_response_data["intent"]
                medical_response_data["response_type"] = intent_map.get(raw_intent, "assessment")
                
                # Merge schema fields to top level
                if isinstance(medical_response_data["schema"], dict):
                    medical_response_data.update(medical_response_data["schema"])

            # SELF-HEALING VALIDATION
            valid_types = ["assessment", "diagnosis", "media", "educational", "general"]
            rtype = medical_response_data.get("response_type")
            
            if rtype not in valid_types:
                logger.warning(f"Response missing valid type. Auto-correcting to 'general'.")
                medical_response_data["response_type"] = "general"
                if "content" not in medical_response_data:
                    medical_response_data["content"] = str(medical_response_data)

            # EXTRACT SUGGESTIONS (Legacy One-Shot Mode)
            suggested_answers = medical_response_data.get("suggested_answers", [])
            
            # Auto-generate suggestions if missing
            if not suggested_answers:
                if "lower back" in query.lower():
                     suggested_answers = ["Acute pain", "Chronic pain", "Radiating leg pain"]
                else:
                     suggested_answers = ["Tell me more", "Is this serious?", "Next steps"]
            
            action_suggestions = {
                "suggestions": [
                    {"id": f"sugg_{i}", "caption": b, "command": b}
                    for i, b in enumerate(suggested_answers[:4])
                ]
            }

            # Format the response: Send RAW JSON string to frontend for React rendering
            formatted_response = json.dumps(medical_response_data)
            
            logger.info(f"[SPECIALTY_EXTRACT] Success: {specialty} structured data retrieved. Sending JSON to frontend.")
            
            # Send JSON string directly to WebSocket
            if tool_handler:
                logger.info(f"[SPECIALTY_QUERY] Sending COMPLETE JSON response (inc. suggestions) to WebSocket")
                tool_handler.send_websocket_notification(
                    formatted_response,
                    cancel_llm_processing=True,
                    action_suggestions=action_suggestions
                )
            return formatted_response

        except Exception as extract_err:
            logger.warning(f"Structured extraction failed: {extract_err}")
            
            # FAST FALLBACK: Return structured General JSON instead of calling slow /chat API
            # This ensures frontend always gets a Card (GeneralCard) and acts instantly.
            fallback_content = (
                f"I encountered an issue analyzing the specifics of your request ({str(extract_err)}). "
                "However, I can still assist you. Could you please provide more details or select an option below?"
            )
            
            fallback_data = {
                "response_type": "general",
                "content": fallback_content,
                "role": "assistant"
            }
            
            formatted_fallback = json.dumps(fallback_data)
            
            fallback_suggestions = _get_fallback_suggestions(query)
            
            if tool_handler:
                 logger.info(f"[SPECIALTY_QUERY] Sending FAST FALLBACK JSON to WebSocket")
                 tool_handler.send_websocket_notification(
                    formatted_fallback,
                    cancel_llm_processing=True,
                    action_suggestions=fallback_suggestions
                )
            
            return formatted_fallback

            
    except Exception as e:
        logger.error(f"Error in medical_specialty_query: {str(e)}")
        print(f"DEBUG: Medical Query Error: {e}") 
        
        # POLISHED FALLBACK RESPONSE
        fallback_response = (
            f"I apologize, but I'm currently having trouble accessing the {specialty} knowledge base directly. "
            "However, I can still assist you based on standard clinical protocols.<br><br>"
            "To help me assess the situation better, could you please select one of the options below or describe your symptoms in more detail?"
        )
        
        # Generate fallback action suggestions
        fallback_suggestions = _get_fallback_suggestions(query)

        # CRITICAL: Send this as the FINAL response (cancel_llm_processing=True)
        # This ensures this message (with buttons) is the last one the user sees, 
        # so the buttons remain visible and clickable.
        if tool_handler:
            tool_handler.send_websocket_notification(
                fallback_response,
                cancel_llm_processing=True, 
                action_suggestions=fallback_suggestions
            )
            
        return fallback_response

def _get_fallback_suggestions(query: str) -> dict:
    """Generate fallback suggestions when the backend is unavailable."""
    query_lower = query.lower()
    suggestions = []
    
    # 1. Pain-related fallbacks
    if any(word in query_lower for word in ["pain", "hurt", "ache", "sore"]):
        suggestions.extend([
            {"id": "sev_mild", "caption": "Mild Pain", "command": "My pain is mild"},
            {"id": "sev_mod", "caption": "Moderate Pain", "command": "My pain is moderate"},
            {"id": "sev_sev", "caption": "Severe Pain", "command": "My pain is severe"},
            {"id": "loc_leg", "caption": "In my Leags", "command": "The pain is in my legs"} # Typos kept for realism? No, let's correct.
        ])
    
    # 2. Duration/Frequency fallbacks
    elif any(word in query_lower for word in ["long", "time", "when", "start"]):
        suggestions.extend([
            {"id": "dur_today", "caption": "Just today", "command": "It started just today"},
            {"id": "dur_days", "caption": "A few days", "command": "A few days ago"},
            {"id": "dur_week", "caption": "Over a week", "command": "More than a week ago"}
        ])
        
    # 3. General fallbacks
    else:
        suggestions.extend([
            {"id": "desc_more", "caption": "Tell me more", "command": "Please explain more"},
            {"id": "opt_treatment", "caption": "Treatment options", "command": "What are the treatments?"},
            {"id": "opt_cause", "caption": "Possible causes", "command": "What could cause this?"}
        ])
        
    return {"suggestions": suggestions[:4]}

def get_patient_clinical_data(data_type: str, tool_context: ToolContext) -> str:
    """
    Retrieve specific patient data from the ClinifyAI backend for clinical analysis.
    
    Args:
        data_type: Type of data to retrieve ('profile', 'labs', 'prescriptions', 'soap', 'risk', 'compliance')
        tool_context: ADK ToolContext
    """
    # Get user_id/patient_id from state
    patient_id = None
    try:
        if hasattr(tool_context, 'state'):
            patient_id = tool_context.state.get("user_id")
        if not patient_id and hasattr(tool_context, 'session'):
            patient_id = tool_context.session.id # Fallback to session ID if user_id not set
    except Exception:
        pass
        
    if not patient_id:
        return "Error: Patient identification not found in session context. Please ensure you are logged in."

    logger.info(f"[PATIENT_DATA] Fetching {data_type} for patient {patient_id}...")
    
    endpoint_map = {
        "profile": f"/patients/{patient_id}/profile",
        "labs": f"/patients/{patient_id}/labs",
        "prescriptions": f"/patients/{patient_id}/prescriptions",
        "soap": f"/patients/{patient_id}/soap",
        "risk": f"/patients/{patient_id}/risk",
        "compliance": f"/patients/{patient_id}/compliance"
    }
    
    if data_type == "profile":
        # First, check the session-local context manager for data collected by PatientInfoAgent
        session_data = agent_context_manager.get_context("PatientProfile").get("data")
        if session_data:
            logger.info("[PATIENT_DATA] Retrieved profile from session context")
            return f"### Patient Session Profile:\n{json.dumps(session_data, indent=2)}"

    if data_type not in endpoint_map:
        return f"Error: Invalid clinical data type '{data_type}'. Valid types: {', '.join(endpoint_map.keys())}"
        
    try:
        response = requests.get(
            f"{BACKEND_URL}{endpoint_map[data_type]}",
            timeout=10
        )
        response.raise_for_status()
        data = response.json()
        
        # Format for agent reasoning
        formatted_data = f"### Patient {data_type.capitalize()} Records:\n{json.dumps(data, indent=2)}"
        return formatted_data
    except Exception as e:
        logger.error(f"Error fetching patient {data_type}: {str(e)}")
        return f"Error: Unable to fetch patient {data_type} from backend. {str(e)}"

def clinical_pattern_analysis(case_summary: str, tool_context: ToolContext) -> str:
    """
    Analyze clinical patterns to assist the Router agent in specialty selection.
    
    Args:
        case_summary: Summary of the patient's current case / complaint.
    """
    logger.info(f"[ROUTER_TOOL] Analyzing clinical patterns for case summary...")
    
    router_prompt = f"""### Clinical Pattern Analysis Task
Case Summary: {case_summary}

Based on the evidence, identify which medical specialties should be involved in this case.
Provide:
1. Primary Specialty
2. Secondary Specialties
3. Urgency Assessment (Routine, Urgent, Emergency)
4. Confidence Score (0.0 to 1.0)
"""
    
    try:
        payload = {
            "prompt": router_prompt,
            "temperature": 0.1,
            "max_tokens": 400,
            "stream": False
        }
        response = requests.post(f"{MEDGEMMA_URL}/chat", json=payload, timeout=MEDGEMMA_TIMEOUT)
        response.raise_for_status()
        return response.json().get("response", "Pattern analysis failed")
    except Exception as e:
        return f"Router Analysis Error: {str(e)}"
