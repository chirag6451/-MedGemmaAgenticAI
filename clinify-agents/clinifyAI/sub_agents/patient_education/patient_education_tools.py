import json
import logging
import os
import requests
from google.adk.tools import ToolContext
from clinifyAI.context_manager import agent_context_manager
from clinifyAI.utils.tool_response_handler import create_tool_handler

logger = logging.getLogger(__name__)

MEDGEMMA_URL = os.getenv("MEDGEMMA_URL", "http://localhost:8000")

EDUCATION_SCHEMA = {
    "type": "object",
    "properties": {
        "title": {"type": "string"},
        "simple_explanation": {"type": "string"},
        "what_it_means": {"type": "string"},
        "what_to_do": {"type": "array", "items": {"type": "string"}},
        "what_to_avoid": {"type": "array", "items": {"type": "string"}},
        "when_to_seek_help": {"type": "array", "items": {"type": "string"}},
        "faq": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "question": {"type": "string"},
                    "answer": {"type": "string"}
                }
            }
        },
        "complexity_level": {"type": "string", "enum": ["simple", "moderate", "detailed"]}
    },
    "required": ["title", "simple_explanation", "what_it_means", "what_to_do", "complexity_level"]
}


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


def explain_diagnosis(diagnosis: str, complexity_level: str = "simple", tool_context: ToolContext = None) -> str:
    """
    Explain a diagnosis in patient-friendly language.
    """
    logger.info("[PATIENT_EDU] Explaining diagnosis")
    try:
        tool_handler = create_tool_handler("PatientEducationAgent")
    except Exception:
        tool_handler = None

    complexity = (complexity_level or "simple").lower()
    if complexity not in {"simple", "moderate", "detailed"}:
        complexity = "simple"

    patient_summary = _get_patient_profile_summary()

    prompt = f"""
    You are a patient education specialist.

    ### PATIENT PROFILE:
    {patient_summary}

    ### DIAGNOSIS:
    {diagnosis}

    ### INSTRUCTIONS:
    1. Explain the diagnosis at a {complexity} complexity level.
    2. Use simple analogies where helpful.
    3. Provide practical next steps and warning signs.
    4. Return ONLY valid JSON matching the schema.
    """

    schema_description = """JSON with keys: 
    title (string), 
    simple_explanation (string), 
    what_it_means (string), 
    what_to_do (list of strings), 
    what_to_avoid (list of strings), 
    when_to_seek_help (list of strings), 
    faq (list of objects with keys: question, answer), 
    complexity_level (string: simple/moderate/detailed)"""

    payload = {
        "prompt": f"Extract a structured {complexity} complexity patient education explanation for the diagnosis.",
        "schema_description": schema_description,
        "text_content": prompt,
        "temperature": 0.3,
        "max_tokens": 1400
    }

    try:
        response = requests.post(
            f"{MEDGEMMA_URL}/chat_extract",
            headers={"accept": "application/json", "Content-Type": "application/json"},
            json=payload,
            timeout=60
        )
        response.raise_for_status()
        education_data = response.json()
        education_data["response_type"] = "patient_education"

        formatted = json.dumps(education_data)

        if tool_handler:
            tool_handler.send_websocket_notification(formatted)

        return formatted

    except Exception as exc:
        logger.error(f"Diagnosis explanation failed: {exc}")
        return json.dumps({
            "response_type": "general",
            "content": f"Failed to explain diagnosis: {str(exc)}"
        })


def explain_lab_results(lab_data: str, tool_context: ToolContext) -> str:
    """
    Explain lab results in patient-friendly language.
    """
    logger.info("[PATIENT_EDU] Explaining lab results")
    try:
        tool_handler = create_tool_handler("PatientEducationAgent")
    except Exception:
        tool_handler = None

    patient_summary = _get_patient_profile_summary()
    lab_context = lab_data

    if not lab_context:
        last_analysis = agent_context_manager.get_context("MediaProcessingAgent").get("last_analysis")
        if last_analysis:
            lab_context = json.dumps(last_analysis)

    prompt = f"""
    You are a patient education specialist.

    ### PATIENT PROFILE:
    {patient_summary}

    ### LAB RESULTS:
    {lab_context or "No lab data provided."}

    ### INSTRUCTIONS:
    1. Explain the lab results in simple language.
    2. Highlight what's normal vs concerning.
    3. Provide tips on what to do next and when to seek help.
    4. Return ONLY valid JSON matching the schema.
    """

    schema_description = """JSON with keys: 
    title (string), 
    simple_explanation (string), 
    what_it_means (string), 
    what_to_do (list of strings), 
    what_to_avoid (list of strings), 
    when_to_seek_help (list of strings), 
    faq (list of objects with keys: question, answer), 
    complexity_level (string: simple/moderate/detailed)"""

    payload = {
        "prompt": "Extract a structured patient-friendly explanation for the lab results.",
        "schema_description": schema_description,
        "text_content": prompt,
        "temperature": 0.3,
        "max_tokens": 1400
    }

    try:
        response = requests.post(
            f"{MEDGEMMA_URL}/chat_extract",
            headers={"accept": "application/json", "Content-Type": "application/json"},
            json=payload,
            timeout=60
        )
        response.raise_for_status()
        education_data = response.json()
        education_data["response_type"] = "patient_education"

        formatted = json.dumps(education_data)

        if tool_handler:
            tool_handler.send_websocket_notification(formatted)

        return formatted

    except Exception as exc:
        logger.error(f"Lab explanation failed: {exc}")
        return json.dumps({
            "response_type": "general",
            "content": f"Failed to explain lab results: {str(exc)}"
        })


def explain_treatment_plan(treatment: str, tool_context: ToolContext) -> str:
    """
    Explain a treatment plan in patient-friendly language.
    """
    logger.info("[PATIENT_EDU] Explaining treatment plan")
    try:
        tool_handler = create_tool_handler("PatientEducationAgent")
    except Exception:
        tool_handler = None

    patient_summary = _get_patient_profile_summary()

    prompt = f"""
    You are a patient education specialist.

    ### PATIENT PROFILE:
    {patient_summary}

    ### TREATMENT PLAN:
    {treatment}

    ### INSTRUCTIONS:
    1. Explain why each treatment is recommended.
    2. Provide practical tips for adherence.
    3. Highlight side effects or safety notes.
    4. Return ONLY valid JSON matching the schema.
    """

    schema_description = """JSON with keys: 
    title (string), 
    simple_explanation (string), 
    what_it_means (string), 
    what_to_do (list of strings), 
    what_to_avoid (list of strings), 
    when_to_seek_help (list of strings), 
    faq (list of objects with keys: question, answer), 
    complexity_level (string: simple/moderate/detailed)"""

    payload = {
        "prompt": "Extract a structured patient-friendly explanation for the treatment plan.",
        "schema_description": schema_description,
        "text_content": prompt,
        "temperature": 0.3,
        "max_tokens": 1400
    }

    try:
        response = requests.post(
            f"{MEDGEMMA_URL}/chat_extract",
            headers={"accept": "application/json", "Content-Type": "application/json"},
            json=payload,
            timeout=60
        )
        response.raise_for_status()
        education_data = response.json()
        education_data["response_type"] = "patient_education"

        formatted = json.dumps(education_data)

        if tool_handler:
            tool_handler.send_websocket_notification(formatted)

        return formatted

    except Exception as exc:
        logger.error(f"Treatment plan explanation failed: {exc}")
        return json.dumps({
            "response_type": "general",
            "content": f"Failed to explain treatment plan: {str(exc)}"
        })
