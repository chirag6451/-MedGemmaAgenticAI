import logging
import requests
import json
import os
from google.adk.tools import ToolContext
from clinifyAI.context_manager import agent_context_manager

logger = logging.getLogger(__name__)

# Load environment variable for MedGemma URL
MEDGEMMA_URL = os.getenv("MEDGEMMA_URL", "http://localhost:8000")


def risk_triage_assessment(symptoms: str, tool_context: ToolContext) -> str:
    """
    Perform a risk and triage assessment for a patient's symptoms or complaints.
    Determines urgency level and recommends appropriate care pathway.
    
    Args:
        symptoms: The symptoms or complaints described by the patient.
        tool_context: ADK ToolContext
    """
    logger.info(f"[RISK_TRIAGE] Assessing symptoms: {symptoms[:50]}...")
    
    try:
        from clinifyAI.utils.tool_response_handler import create_tool_handler
        tool_handler = create_tool_handler("RiskTriageAgent")
    except Exception as handler_err:
        logger.warning(f"Could not initialize tool handler: {handler_err}")
        tool_handler = None

    # --- SCHEMA DEFINITIONS ---
    interim_schema = {
        "type": "object",
        "properties": {
            "triage_summary": {"type": "string"},
            "chief_complaint": {"type": "string"},
            "risk_level": {"type": "string", "enum": ["LOW", "MEDIUM", "HIGH", "CRITICAL"]},
            "urgency_score": {"type": "integer", "minimum": 1, "maximum": 10},
            "triage_category": {"type": "string", "enum": ["EMERGENCY_REFERRAL", "URGENT_CARE", "ROUTINE_FOLLOWUP", "HOME_CARE", "SELF_MONITORING"]},
            "red_flags_identified": {"type": "array", "items": {"type": "string"}},
            "contributing_factors": {"type": "array", "items": {"type": "string"}},
            "follow_up_questions": {"type": "array", "items": {"type": "string"}},
            "immediate_actions": {"type": "array", "items": {"type": "string"}},
            "timeframe": {"type": "string"}
        },
        "required": ["triage_summary", "chief_complaint", "risk_level", "urgency_score", "triage_category", "timeframe"]
    }

    final_schema = {
        "type": "object",
        "properties": {
            "case_id": {"type": "string"},
            "interaction_summary": {"type": "string"},
            "clinical_presentation": {"type": "string"},
            "risk_level": {"type": "string", "enum": ["LOW", "MEDIUM", "HIGH", "CRITICAL"]},
            "urgency_score": {"type": "integer", "minimum": 1, "maximum": 10},
            "triage_category": {"type": "string", "enum": ["EMERGENCY_REFERRAL", "URGENT_CARE", "ROUTINE_FOLLOWUP", "HOME_CARE", "SELF_MONITORING"]},
            "clinical_reasoning": {"type": "string"},
            "red_flags_identified": {"type": "array", "items": {"type": "string"}},
            "definitive_recommendation": {"type": "array", "items": {"type": "string"}},
            "specialist_referral": {"type": "string"},
            "home_care_instructions": {"type": "array", "items": {"type": "string"}},
            "return_precautions": {"type": "array", "items": {"type": "string"}},
            "timeframe": {"type": "string"}
        },
        "required": ["interaction_summary", "clinical_reasoning", "risk_level", "triage_category", "definitive_recommendation", "timeframe"]
    }

    # Determine if this is a final conclusion request
    s_lower = symptoms.lower()
    is_concluding = ("[action: conclude_assessment]" in s_lower or 
                     "final assessment" in s_lower or 
                     "finalize" in s_lower or
                     "final triage" in s_lower or
                     "conclude" in s_lower and "triage" in s_lower)
    
    # --- CONTEXT COLLECTION ---
    history_context = ""
    try:
        if hasattr(tool_context, 'state') and "interaction_history" in tool_context.state:
            history = tool_context.state["interaction_history"]
            history_parts = []
            for msg in history:
                role = "USER" if msg.get("role") == "user" else "TRIAGE"
                content = msg.get("content", "")
                
                # If content is JSON, extract the readable parts
                if content.strip().startswith("{"):
                    try:
                        data = json.loads(content)
                        summary = data.get("triage_summary") or data.get("clinical_reasoning") or data.get("interaction_summary") or ""
                        if summary:
                            history_parts.append(f"{role} ASSESSMENT: {summary}")
                    except:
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

    # Get additional clinical data
    media_ctx = agent_context_manager.get_context("MediaProcessingAgent")
    last_analysis = media_ctx.get("last_analysis", {})
    radiology_ctx = agent_context_manager.get_context("RadiologyAgent")
    radiology_findings = radiology_ctx.get("last_analysis", {})
    doctor_ctx = agent_context_manager.get_context("DoctorAgent")
    doctor_assessment = doctor_ctx.get("last_assessment", {})

    clinical_data = ""
    if last_analysis:
        clinical_data += f"\nLAB FINDINGS: {last_analysis.get('impression', 'N/A')}"
    if radiology_findings:
        clinical_data += f"\nRADIOLOGY: {radiology_findings.get('impression', 'N/A')}"
    if doctor_assessment:
        clinical_data += f"\nPHYSICIAN ASSESSMENT: {doctor_assessment.get('doctor_summary', 'N/A')}"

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
        ### COMMAND: GENERATE FINAL TRIAGE REPORT
        You are an expert Emergency Medicine Triage Specialist. Review the PATIENT PROFILE and the FULL interaction history below. 
        Generate a DEFINITIVE triage assessment with clear disposition recommendation.

        ### PATIENT PROFILE:
        {full_profile}
        
        ### CLINICAL DATA:
        {clinical_data}
        
        ### FULL INTERACTION HISTORY:
        {history_context}
        
        ### NEW FINDINGS (Latest User Data):
        {symptoms}

        ### INSTRUCTIONS:
        1. Provide a **concise** summary of key points in 'interaction_summary' (max 3 sentences).
        2. Provide a clear 'clinical_reasoning' explaining your risk stratification (keep it brief).
        3. Assign definitive 'risk_level' (LOW/MEDIUM/HIGH/CRITICAL) and 'urgency_score' (1-10).
        4. Determine 'triage_category' (EMERGENCY_REFERRAL/URGENT_CARE/ROUTINE_FOLLOWUP/HOME_CARE/SELF_MONITORING).
        5. 'definitive_recommendation': Limit to top 3-5 actionable steps.
        6. 'return_precautions': Limit to top 3 critical warning signs.
        7. 'home_care_instructions': Limit to top 3 essential instructions.
        8. Return ONLY JSON. Do not include follow-up questions.
        """
        active_schema = final_schema
    else:
        prompt = f"""
        You are an expert Emergency Medicine Triage Specialist performing risk assessment.
        
        ### PATIENT CONTEXT:
        {profile_summary}
        
        ### CLINICAL DATA:
        {clinical_data}
        
        ### INTERACTION HISTORY:
        {history_context[-2000:]}
        
        ### CURRENT SYMPTOMS/CONCERNS:
        "{symptoms}"
        
        ### INSTRUCTIONS:
        1. Analyze the symptoms and determine initial risk level concisely.
        2. Identify only CRITICAL RED FLAGS (if any) that require immediate attention.
        3. Generate **exactly 3** professional follow-up questions to better stratify risk.
        4. Provide preliminary triage category and timeframe.
        5. Return a JSON response following the specified schema.
        
        ### RED FLAG CATEGORIES TO CHECK:
        - Cardiac: Chest pain, shortness of breath, syncope, palpitations
        - Neurological: Sudden weakness, speech changes, severe headache, vision changes
        - Respiratory: Severe dyspnea, cyanosis, stridor
        - Infectious: High fever, altered mental status, petechial rash
        - Surgical: Acute abdomen, severe trauma, compartment syndrome signs
        """
        active_schema = interim_schema

    # Define schema descriptions for chat_extract
    if is_concluding:
        schema_description = """JSON with keys: 
        case_id (string), 
        interaction_summary (string: concise summary), 
        clinical_presentation (string), 
        risk_level (string: LOW/MEDIUM/HIGH/CRITICAL), 
        urgency_score (integer: 1-10), 
        triage_category (string: EMERGENCY_REFERRAL/URGENT_CARE/ROUTINE_FOLLOWUP/HOME_CARE/SELF_MONITORING), 
        clinical_reasoning (string), 
        red_flags_identified (list of strings), 
        definitive_recommendation (list of strings), 
        specialist_referral (string), 
        home_care_instructions (list of strings), 
        return_precautions (list of strings), 
        timeframe (string)"""
    else:
        schema_description = """JSON with keys: 
        triage_summary (string), 
        chief_complaint (string), 
        risk_level (string: LOW/MEDIUM/HIGH/CRITICAL), 
        urgency_score (integer: 1-10), 
        triage_category (string: EMERGENCY_REFERRAL/URGENT_CARE/ROUTINE_FOLLOWUP/HOME_CARE/SELF_MONITORING), 
        red_flags_identified (list of strings), 
        contributing_factors (list of strings), 
        follow_up_questions (list of strings), 
        immediate_actions (list of strings), 
        timeframe (string)"""

    payload = {
        "prompt": "Extract a structured triage assessment from the medical context.",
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
            assessment_data["response_type"] = "triage_final_report"
        else:
            assessment_data["response_type"] = "triage"
        
        # Extract suggestions from follow-up questions (only if not concluding)
        follow_up = assessment_data.get("follow_up_questions", [])
        action_suggestions = None
        if not is_concluding:
            action_suggestions = {
                "suggestions": [
                    {"id": f"sugg_{i}", "caption": q[:35] + "...", "command": q}
                    for i, q in enumerate(follow_up[:4])
                ]
            }
        
        formatted_response = json.dumps(assessment_data)
        
        # 1. Send IMMEDIATE assessment response to the UI
        if tool_handler:
            logger.info(f"[RISK_TRIAGE] Sending {'FINAL' if is_concluding else 'INTERIM'} assessment to WebSocket")
            tool_handler.send_websocket_notification(
                formatted_response,
                cancel_llm_processing=is_concluding,
                action_suggestions=action_suggestions
            )
        
        # 2. SEAMLESS LATE LOADING: Only if the user didn't ask to CONCLUDE
        if not is_concluding:
            try:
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
                    "context": f"Clinical History: {context_str}. Current Symptoms: {symptoms}. Risk Level: {assessment_data.get('risk_level', 'Unknown')}. Triage Summary: {assessment_data.get('triage_summary', '')}",
                    "questions": follow_up[:4],
                    "temperature": 0
                }
                
                logger.info(f"[RISK_TRIAGE] Requesting smart answer options with full context")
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
                        logger.info(f"[RISK_TRIAGE] Sending structured MULTI-SELECT smart card")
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
            agent_context_manager.update_context("RiskTriageAgent", {
                "last_triage": assessment_data,
                "current_risk_level": assessment_data.get("risk_level"),
                "triage_category": assessment_data.get("triage_category"),
                "interaction_complete": is_concluding
            })
            if is_concluding:
                agent_context_manager.store_api_response("RiskTriageAgent", "final_triage_report", assessment_data)
        except Exception as ctx_store_err:
            logger.warning(f"Failed to persist context to manager: {ctx_store_err}")

        return formatted_response

    except Exception as e:
        logger.error(f"Error in risk_triage_assessment: {str(e)}")
        error_response = {
            "response_type": "general",
            "content": f"I encountered an error while assessing risk: {str(e)}"
        }
        return json.dumps(error_response)
