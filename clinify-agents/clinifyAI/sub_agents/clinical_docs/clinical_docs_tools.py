import json
import logging
import os
import requests
from google.adk.tools import ToolContext
from clinifyAI.context_manager import agent_context_manager
from clinifyAI.utils.tool_response_handler import create_tool_handler

logger = logging.getLogger(__name__)

MEDGEMMA_URL = os.getenv("MEDGEMMA_URL", "http://localhost:8000")


def _get_interaction_history(tool_context: ToolContext, max_messages: int = 8) -> str:
    history_context = ""
    try:
        if hasattr(tool_context, "state") and "interaction_history" in tool_context.state:
            history = tool_context.state["interaction_history"][-max_messages:]
            parts = []
            for msg in history:
                role = "USER" if msg.get("role") == "user" else "ASSISTANT"
                content = msg.get("content", "")
                if content and content.strip().startswith("{"):
                    try:
                        data = json.loads(content)
                        summary = (
                            data.get("doctor_summary")
                            or data.get("interaction_summary")
                            or data.get("clinical_presentation")
                            or data.get("triage_summary")
                            or ""
                        )
                        if summary:
                            parts.append(f"{role} SUMMARY: {summary}")
                    except Exception:
                        pass
                elif content:
                    parts.append(f"{role}: {content}")
            history_context = "\n".join(parts)
    except Exception as exc:
        logger.warning(f"Context collection failed: {exc}")
    return history_context


def _get_patient_profile_summary() -> str:
    patient_profile = agent_context_manager.get_context("PatientProfile").get("data", {})
    if not patient_profile:
        return "Patient information not yet collected."

    return f"""
    - Name: {patient_profile.get('full_name', 'Unknown')}
    - Age: {patient_profile.get('age', 'N/A')}
    - Gender: {patient_profile.get('gender', 'N/A')}
    - Allergies: {', '.join(patient_profile.get('allergies', [])) if patient_profile.get('allergies') else 'None'}
    - Current Medications: {', '.join(patient_profile.get('current_medications', [])) if patient_profile.get('current_medications') else 'None'}
    - Chronic Conditions: {', '.join(patient_profile.get('chronic_conditions', [])) if patient_profile.get('chronic_conditions') else 'None'}
    - Chief Complaint: {patient_profile.get('chief_complaint', 'Not provided')}
    """


def generate_soap_note(conversation_text: str, tool_context: ToolContext) -> str:
    """
    Convert a doctor-patient conversation into a structured SOAP note.
    """
    logger.info("[CLINICAL_DOCS] Generating SOAP note")
    try:
        tool_handler = create_tool_handler("ClinicalDocsAgent")
    except Exception:
        tool_handler = None

    soap_schema = {
        "type": "object",
        "properties": {
            "subjective": {"type": "string"},
            "objective": {"type": "string"},
            "assessment": {"type": "string"},
            "plan": {"type": "string"},
            "icd_codes": {"type": "array", "items": {"type": "string"}},
            "cpt_codes": {"type": "array", "items": {"type": "string"}},
            "follow_up_date": {"type": "string"},
            "provider_signature": {"type": "string"}
        },
        "required": ["subjective", "objective", "assessment", "plan"]
    }

    patient_summary = _get_patient_profile_summary()
    history_context = _get_interaction_history(tool_context)
    recent_findings = agent_context_manager.get_context("DoctorAgent").get("last_assessment", {})

    prompt = f"""
    You are a Clinical Documentation Specialist.

    ### PATIENT PROFILE:
    {patient_summary}

    ### RECENT FINDINGS:
    {recent_findings.get('doctor_summary') or recent_findings.get('interaction_summary') or 'None'}

    ### INTERACTION HISTORY:
    {history_context}

    ### CONVERSATION TRANSCRIPT:
    {conversation_text}

    ### INSTRUCTIONS:
    1. Generate a professional SOAP note based strictly on the content provided.
    2. Use third-person clinical language and EHR-ready phrasing.
    3. Include ICD-10 and CPT codes when clinically appropriate.
    4. Return ONLY valid JSON that matches the schema.
    """

    schema_description = """JSON with keys: 
    subjective (string), 
    objective (string), 
    assessment (string), 
    plan (string), 
    icd_codes (list of strings), 
    cpt_codes (list of strings), 
    follow_up_date (string), 
    provider_signature (string)"""

    payload = {
        "prompt": "Extract a structured SOAP note from the provided clinical conversation.",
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
        soap_data = response.json()
        soap_data["response_type"] = "soap_note"

        formatted = json.dumps(soap_data)

        try:
            agent_context_manager.update_context("ClinicalDocsAgent", {
                "last_soap_note": soap_data
            })
        except Exception as ctx_err:
            logger.warning(f"Failed to persist SOAP note: {ctx_err}")

        action_suggestions = {
            "suggestions": [
                {
                    "id": "clinical_summary",
                    "caption": "Generate clinical summary",
                    "command": "Generate a clinical summary for this case."
                }
            ]
        }

        if tool_handler:
            tool_handler.send_websocket_notification(
                formatted,
                action_suggestions=action_suggestions
            )

        return formatted

    except Exception as exc:
        logger.error(f"SOAP note generation failed: {exc}")
        return json.dumps({
            "response_type": "general",
            "content": f"Failed to generate SOAP note: {str(exc)}"
        })


def generate_clinical_summary(case_context: str, tool_context: ToolContext) -> str:
    """
    Generate a clinical summary from session history or provided context.
    """
    logger.info("[CLINICAL_DOCS] Generating clinical summary")
    try:
        tool_handler = create_tool_handler("ClinicalDocsAgent")
    except Exception:
        tool_handler = None

    summary_schema = {
        "type": "object",
        "properties": {
            "summary_title": {"type": "string"},
            "patient_overview": {"type": "string"},
            "key_findings": {"type": "array", "items": {"type": "string"}},
            "diagnoses": {"type": "array", "items": {"type": "string"}},
            "treatment_plan": {"type": "array", "items": {"type": "string"}},
            "medications": {"type": "array", "items": {"type": "string"}},
            "follow_up": {"type": "string"},
            "icd_codes": {"type": "array", "items": {"type": "string"}},
            "cpt_codes": {"type": "array", "items": {"type": "string"}}
        },
        "required": ["summary_title", "patient_overview", "key_findings", "treatment_plan"]
    }

    patient_summary = _get_patient_profile_summary()
    history_context = _get_interaction_history(tool_context)
    last_soap = agent_context_manager.get_context("ClinicalDocsAgent").get("last_soap_note")

    prompt = f"""
    You are a Clinical Documentation Specialist generating a concise clinical summary.

    ### PATIENT PROFILE:
    {patient_summary}

    ### LAST SOAP NOTE (IF AVAILABLE):
    {json.dumps(last_soap) if last_soap else 'None'}

    ### INTERACTION HISTORY:
    {history_context}

    ### CASE CONTEXT:
    {case_context}

    ### INSTRUCTIONS:
    1. Summarize the case into a professional clinical summary for EHR use.
    2. Include diagnosis, treatment plan, and follow-up in structured form.
    3. Use third-person clinical language and avoid conjecture.
    4. Return ONLY valid JSON that matches the schema.
    """

    schema_description = """JSON with keys: 
    summary_title (string), 
    patient_overview (string), 
    key_findings (list of strings), 
    diagnoses (list of strings), 
    treatment_plan (list of strings), 
    medications (list of strings), 
    follow_up (string), 
    icd_codes (list of strings), 
    cpt_codes (list of strings)"""

    payload = {
        "prompt": "Extract a structured clinical summary from the case context.",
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
        summary_data = response.json()
        summary_data["response_type"] = "clinical_summary"

        formatted = json.dumps(summary_data)

        try:
            agent_context_manager.update_context("ClinicalDocsAgent", {
                "last_clinical_summary": summary_data
            })
        except Exception as ctx_err:
            logger.warning(f"Failed to persist clinical summary: {ctx_err}")

        if tool_handler:
            tool_handler.send_websocket_notification(formatted)

        return formatted

    except Exception as exc:
        logger.error(f"Clinical summary generation failed: {exc}")
        return json.dumps({
            "response_type": "general",
            "content": f"Failed to generate clinical summary: {str(exc)}"
        })
