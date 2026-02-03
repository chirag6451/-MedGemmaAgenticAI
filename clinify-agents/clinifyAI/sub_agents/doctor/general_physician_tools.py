import logging
import requests
import json
import os
from google.adk.tools import ToolContext
from clinifyAI.context_manager import agent_context_manager

logger = logging.getLogger(__name__)

# Load environment variable for MedGemma URL
MEDGEMMA_URL = os.getenv("MEDGEMMA_URL", "http://localhost:8000")

def general_physician_assessment(symptoms: str, tool_context: ToolContext) -> str:
    """
    Perform a general physician assessment for a patient's symptoms or complaints.
    
    Args:
        symptoms: The symptoms or complaints described by the patient (e.g., 'chest pain', 'back pain').
        tool_context: ADK ToolContext
    """
    logger.info(f"[GENERAL_PHYSICIAN] Assessing symptoms: {symptoms[:50]}...")
    
    try:
        from clinifyAI.utils.tool_response_handler import create_tool_handler
        tool_handler = create_tool_handler("GeneralPhysicianAgent")
    except Exception as handler_err:
        logger.warning(f"Could not initialize tool handler: {handler_err}")
        tool_handler = None

    # --- SCHEMA DEFINITIONS ---
    interim_schema = {
        "type": "object",
        "properties": {
            "symptom_analysis": {"type": "string"},
            "chief_complaint": {"type": "string"},
            "doctor_summary": {"type": "string"},
            "probable_category": {"type": "string"},
            "possible_causes": {"type": "array", "items": {"type": "string"}},
            "red_flags_to_check": {"type": "array", "items": {"type": "string"}},
            "follow_up_questions": {"type": "array", "items": {"type": "string"}},
            "next_steps": {"type": "array", "items": {"type": "string"}},
            "urgency_level": {"type": "string", "enum": ["Low", "Moderate", "High", "Emergency"]}
        },
        "required": ["symptom_analysis", "chief_complaint", "doctor_summary", "urgency_level"]
    }

    final_schema = {
        "type": "object",
        "properties": {
            "case_id": {"type": "string"},
            "interaction_summary": {"type": "string"},
            "clinical_presentation_detailed": {"type": "string"},
            "differential_diagnosis": {"type": "array", "items": {"type": "string"}},
            "clinical_reasoning": {"type": "string"},
            "technical_assessment": {"type": "string"},
            "definitive_plan": {"type": "array", "items": {"type": "string"}},
            "patient_education_summary": {"type": "string"},
            "urgency_level": {"type": "string", "enum": ["Low", "Moderate", "High", "Emergency"]}
        },
        "required": ["interaction_summary", "clinical_reasoning", "technical_assessment", "definitive_plan"]
    }

    # Determine if this is a final conclusion request
    s_lower = symptoms.lower()
    is_concluding = ("[action: conclude_assessment]" in s_lower or 
                     "final assessment" in s_lower or 
                     "finalize" in s_lower or
                     "conclusion" in s_lower or
                     "conclude" in s_lower and "assessment" in s_lower)
    
    # --- CONTEXT COLLECTION ---
    history_context = ""
    try:
        if hasattr(tool_context, 'state') and "interaction_history" in tool_context.state:
            history = tool_context.state["interaction_history"]
            history_parts = []
            for msg in history:
                role = "USER" if msg.get("role") == "user" else "DOCTOR"
                content = msg.get("content", "")
                
                # If content is JSON, extract the readable parts
                if content.strip().startswith("{"):
                    try:
                        data = json.loads(content)
                        # Extract most relevant summary field
                        summary = data.get("doctor_summary") or data.get("symptom_analysis") or data.get("interaction_summary") or data.get("technical_assessment") or ""
                        if summary:
                            history_parts.append(f"{role} ASSESSMENT: {summary}")
                    except:
                        # Fallback if parsing fails
                        pass
                elif content:
                    history_parts.append(f"{role}: {content}")
            
            history_context = "\n".join(history_parts)
    except Exception as e:
        logger.warning(f"Context collection failed: {e}")

    # Get patient profile from context manager
    patient_profile = agent_context_manager.get_context("PatientProfile").get("data", {})
    profile_summary = "Patient information not yet collected."
    if patient_profile:
        profile_summary = f"""
        - Name: {patient_profile.get('full_name', 'Unknown')}
        - Age: {patient_profile.get('age', 'N/A')}
        - Gender: {patient_profile.get('gender', 'N/A')}
        - Allergies: {', '.join(patient_profile.get('allergies', [])) if patient_profile.get('allergies') else 'None reported'}
        - Current Medications: {', '.join(patient_profile.get('current_medications', [])) if patient_profile.get('current_medications') else 'None reported'}
        - Chronic Conditions: {', '.join(patient_profile.get('chronic_conditions', [])) if patient_profile.get('chronic_conditions') else 'None reported'}
        """

    if is_concluding:
        full_profile = "No profile available."
        if patient_profile:
            full_profile = f"""
            - Patient Name: {patient_profile.get('full_name', 'N/A')}
            - Age: {patient_profile.get('age', 'N/A')}
            - Gender: {patient_profile.get('gender', 'N/A')}
            - Known Allergies: {', '.join(patient_profile.get('allergies', [])) if patient_profile.get('allergies') else 'None'}
            - Current Medications: {', '.join(patient_profile.get('current_medications', [])) if patient_profile.get('current_medications') else 'None'}
            - Chronic Conditions: {', '.join(patient_profile.get('chronic_conditions', [])) if patient_profile.get('chronic_conditions') else 'None'}
            """

        prompt = f"""
        ### COMMAND: GENERATE FINAL MEDICAL REPORT
        You are an expert physician. Review the PATIENT PROFILE and the FULL interaction history below. 
        Generate a TECHNICAL, LOGICAL final assessment that is customized for this specific patient profile.

        ### PATIENT PROFILE:
        {full_profile}
        
        ### FULL INTERACTION HISTORY:
        {history_context}
        
        ### NEW FINDINGS (Latest User Data):
        {symptoms}

        ### INSTRUCTIONS:
        1. Provide a **concise** summary of 'interaction_summary' (max 3 sentences).
        2. Provide a rigorous 'technical_assessment' using medical terminology (brief).
        3. Explain your 'clinical_reasoning' concisely.
        4. List a definitive 'differential_diagnosis' (limit to top 3).
        5. 'definitive_plan': Limit to top 3-5 specific steps.
        6. Return ONLY JSON. Do not include follow-up questions.
        7. DO NOT HALLUCINATE. Only use information from the PATIENT PROFILE, FULL HISTORY, and NEW FINDINGS above.
        """
        active_schema = final_schema
    else:
        # For interim, include structured patient context
        prompt = f"""
        You are an expert physician performing a symptomatic assessment.
        
        ### PATIENT CONTEXT:
        {profile_summary}
        
        ### INTERACTION HISTORY:
        {history_context[-2000:]}
        
        ### CURRENT SYMPTOMS:
        "{symptoms}"
        
        ### INSTRUCTIONS:
        1. Analyze the symptoms concisely in the context of the patient's age/history.
        2. Generate **exactly 3** professional follow-up questions to rule out red flags.
        3. If the patient's name is known, ensure your logic accounts for their clinical profile.
        4. Return a JSON response following the specified schema.
        """
        active_schema = interim_schema

    # Define schema descriptions for chat_extract
    if is_concluding:
        schema_description = """JSON with keys: 
        case_id (string), 
        interaction_summary (string: concise summary), 
        clinical_presentation_detailed (string), 
        differential_diagnosis (list of strings), 
        clinical_reasoning (string), 
        technical_assessment (string), 
        definitive_plan (list of strings), 
        patient_education_summary (string), 
        urgency_level (string: Low/Moderate/High/Emergency)"""
    else:
        schema_description = """JSON with keys: 
        symptom_analysis (string), 
        chief_complaint (string), 
        doctor_summary (string), 
        probable_category (string), 
        possible_causes (list of strings), 
        red_flags_to_check (list of strings), 
        follow_up_questions (list of strings), 
        next_steps (list of strings), 
        urgency_level (string: Low/Moderate/High/Emergency)"""

    payload = {
        "prompt": "Extract a structured clinical assessment from the medical interaction context.",
        "schema_description": schema_description,
        "text_content": prompt,
        "temperature": 0.1,
        "max_tokens": 2048
    }

    try:
        response = requests.post(
            f"{MEDGEMMA_URL}/chat_extract",
            headers={"accept": "application/json", "Content-Type": "application/json"},
            json=payload,
            timeout=60
        )
        response.raise_for_status()
        assessment_data = response.json()
        
        # Add response_type for frontend mapping
        if is_concluding:
            assessment_data["response_type"] = "physician_final_report"
        else:
            assessment_data["response_type"] = "general_physician"
        
        # Extract suggestions from follow-up questions (only if not concluding)
        follow_up = assessment_data.get("follow_up_questions", [])
        action_suggestions = None
        if not is_concluding:
            action_suggestions = {
                "suggestions": [
                    {"id": f"sugg_{i}", "caption": q[:30] + "...", "command": q}
                    for i, q in enumerate(follow_up[:4])
                ]
            }
        
        formatted_response = json.dumps(assessment_data)
        
        # 1. Send IMMEDIATE assessment response to the UI
        if tool_handler:
            logger.info(f"[GENERAL_PHYSICIAN] Sending {'FINAL' if is_concluding else 'INTERIM'} assessment to WebSocket")
            tool_handler.send_websocket_notification(
                formatted_response,
                cancel_llm_processing=is_concluding, # Stop if concluding
                action_suggestions=action_suggestions
            )
        
        # 2. SEAMLESS LATE LOADING: Only if the user didn't ask to CONCLUDE
        if not is_concluding:
            try:
                # Extract full conversation context from session state
                context_str = symptoms
                try:
                    if hasattr(tool_context, 'state') and "interaction_history" in tool_context.state:
                        history = tool_context.state["interaction_history"]
                        context_parts = []
                        for msg in history[-5:]:
                            role = "User" if msg.get("role") == "user" else "Assistant"
                            content = msg.get("content", "")
                            if content and not content.startswith("{"):
                                 context_parts.append(f"{role}: {content}")
                        if context_parts:
                            context_str = " | ".join(context_parts)
                except Exception as context_err:
                    logger.warning(f"Failed to extract session context: {context_err}")

                suggest_payload = {
                    "context": f"Clinical History: {context_str}. Current Symptoms: {symptoms}. Assessment: {assessment_data.get('doctor_summary', '')}",
                    "questions": follow_up[:4],
                    "temperature": 0
                }
                
                logger.info(f"[GENERAL_PHYSICIAN] Requesting smart answer options with full context")
                suggest_resp = requests.post(
                    f"{MEDGEMMA_URL}/suggest_answers",
                    headers={"accept": "application/json", "Content-Type": "application/json"},
                    json=suggest_payload,
                    timeout=30
                )
                
                if suggest_resp.status_code == 200:
                    suggest_data = suggest_resp.json()
                    suggest_data["response_type"] = "smart_followup"
                    suggest_data["symptoms_context"] = symptoms
                    
                    if tool_handler:
                        logger.info(f"[GENERAL_PHYSICIAN] Sending structured MULTI-SELECT smart card")
                        tool_handler.send_websocket_notification(
                            json.dumps(suggest_data), 
                            cancel_llm_processing=True
                        )
                else:
                    logger.warning(f"suggest_answers API error: {suggest_resp.status_code}")
                    if tool_handler:
                        tool_handler.send_websocket_notification("", cancel_llm_processing=True)
                    
            except Exception as late_err:
                logger.warning(f"Could not retrieve smart suggestions: {late_err}")
                if tool_handler:
                     tool_handler.send_websocket_notification("", cancel_llm_processing=True)

        # 3. GLOBAL CONTEXT PRESERVATION
        try:
            agent_context_manager.update_context("DoctorAgent", {
                "last_assessment": assessment_data,
                "current_urgency": assessment_data.get("urgency_level"),
                "interaction_complete": is_concluding
            })
            if is_concluding:
                agent_context_manager.store_api_response("DoctorAgent", "final_clinical_report", assessment_data)
        except Exception as ctx_store_err:
            logger.warning(f"Failed to persist context to manager: {ctx_store_err}")

        return formatted_response

    except Exception as e:
        logger.error(f"Error in general_physician_assessment: {str(e)}")
        error_response = {
            "response_type": "general",
            "content": f"I encountered an error while analyzing your symptoms: {str(e)}"
        }
        return json.dumps(error_response)
