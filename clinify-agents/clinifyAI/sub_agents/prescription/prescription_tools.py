import json
import logging
import os
import requests
from typing import List, Union
from google.adk.tools import ToolContext
from clinifyAI.context_manager import agent_context_manager
from clinifyAI.utils.tool_response_handler import create_tool_handler

logger = logging.getLogger(__name__)

MEDGEMMA_URL = os.getenv("MEDGEMMA_URL", "http://localhost:8000")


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


def generate_prescription(medication_request: str, tool_context: ToolContext) -> str:
    """
    Convert a medication request into a structured prescription with safety checks.
    """
    logger.info("[PRESCRIPTION] Generating prescription")
    try:
        tool_handler = create_tool_handler("PrescriptionAgent")
    except Exception:
        tool_handler = None

    prescription_schema = {
        "type": "object",
        "properties": {
            "medications": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "drug_name": {"type": "string"},
                        "generic_name": {"type": "string"},
                        "drug_class": {"type": "string"},
                        "dosage": {"type": "string"},
                        "frequency": {"type": "string"},
                        "duration": {"type": "string"},
                        "route": {"type": "string"},
                        "instructions": {"type": "string"},
                        "reason": {"type": "string"},
                        "mechanism_of_action": {"type": "string"},
                        "common_side_effects": {"type": "array", "items": {"type": "string"}},
                        "serious_side_effects": {"type": "array", "items": {"type": "string"}},
                        "precautions": {"type": "array", "items": {"type": "string"}},
                        "food_interactions": {"type": "string"},
                        "when_to_seek_help": {"type": "string"}
                    }
                }
            },
            "diagnosis": {"type": "string"},
            "safety_checks": {
                "type": "object",
                "properties": {
                    "allergy_conflicts": {"type": "array", "items": {"type": "string"}},
                    "drug_interactions": {"type": "array", "items": {"type": "string"}},
                    "contraindications": {"type": "array", "items": {"type": "string"}},
                    "dosage_warnings": {"type": "array", "items": {"type": "string"}},
                    "is_safe": {"type": "boolean"},
                    "safety_summary": {"type": "string"}
                }
            },
            "patient_instructions": {"type": "string"},
            "lifestyle_recommendations": {"type": "array", "items": {"type": "string"}},
            "follow_up": {"type": "string"},
            "follow_up_questions": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "question": {"type": "string"},
                        "answer": {"type": "string"}
                    }
                }
            }
        }
    }

    patient_summary = _get_patient_profile_summary()

    prompt = f"""
    You are a clinical prescription specialist and pharmacology expert.

    ### PATIENT PROFILE:
    {patient_summary}

    ### MEDICATION REQUEST:
    {medication_request}

    ### INSTRUCTIONS:
    Generate a comprehensive prescription with the following details for EACH medication:

    1. **Drug Information**: Include drug_name, generic_name, drug_class, and mechanism_of_action.
    2. **Dosing**: Specify dosage, frequency, duration, route, and clear instructions.
    3. **Side Effects**: List common_side_effects (mild, expected) and serious_side_effects (require medical attention).
    4. **Safety**: Include precautions, food_interactions, and when_to_seek_help.
    5. **Safety Checks**: Check for allergy_conflicts, drug_interactions, contraindications, and dosage_warnings. Provide a safety_summary.
    6. **Patient Guidance**: Include patient_instructions and lifestyle_recommendations.
    7. **Follow-up Q&A**: Provide 3-5 follow_up_questions with answers that patients commonly ask about this medication.

    Return ONLY valid JSON matching the schema. Be thorough and clinically accurate.
    """

    schema_description = """JSON with medication details: 
    medications (list of objects with keys: drug_name, generic_name, drug_class, dosage, frequency, duration, route, instructions, reason, mechanism_of_action, common_side_effects, serious_side_effects, precautions, food_interactions, when_to_seek_help), 
    diagnosis (string), 
    safety_checks (object with keys: allergy_conflicts, drug_interactions, contraindications, dosage_warnings, is_safe (bool), safety_summary), 
    patient_instructions (string), 
    lifestyle_recommendations (list of strings), 
    follow_up (string), 
    follow_up_questions (list of objects with keys: question, answer)"""

    payload = {
        "prompt": "Extract a structured prescription from the medication request.",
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
        rx_data = response.json()
        rx_data["response_type"] = "prescription"

        formatted = json.dumps(rx_data)

        try:
            agent_context_manager.update_context("PrescriptionAgent", {
                "last_prescription": rx_data
            })
        except Exception as ctx_err:
            logger.warning(f"Failed to persist prescription: {ctx_err}")

        if tool_handler:
            tool_handler.send_websocket_notification(formatted)

        return formatted

    except Exception as exc:
        logger.error(f"Prescription generation failed: {exc}")
        return json.dumps({
            "response_type": "general",
            "content": f"Failed to generate prescription: {str(exc)}"
        })


def check_medication_safety(medications: Union[List[str], str], tool_context: ToolContext) -> str:
    """
    Run safety checks for a list of medications against patient profile data.
    """
    logger.info("[PRESCRIPTION] Checking medication safety")
    try:
        tool_handler = create_tool_handler("PrescriptionAgent")
    except Exception:
        tool_handler = None

    medications_list = medications
    if isinstance(medications, str):
        medications_list = [m.strip() for m in medications.split(",") if m.strip()]

    safety_schema = {
        "type": "object",
        "properties": {
            "medications": {
                "type": "array",
                "items": {"type": "string"}
            },
            "safety_checks": {
                "type": "object",
                "properties": {
                    "allergy_conflicts": {"type": "array", "items": {"type": "string"}},
                    "drug_interactions": {"type": "array", "items": {"type": "string"}},
                    "dosage_warnings": {"type": "array", "items": {"type": "string"}},
                    "is_safe": {"type": "boolean"}
                },
                "required": ["is_safe"]
            }
        },
        "required": ["safety_checks"]
    }

    patient_summary = _get_patient_profile_summary()

    prompt = f"""
    You are a medication safety specialist.

    ### PATIENT PROFILE:
    {patient_summary}

    ### MEDICATIONS TO CHECK:
    {medications_list}

    ### INSTRUCTIONS:
    1. Check allergy conflicts, drug-drug interactions, and dosage warnings.
    2. Consider current medications and chronic conditions.
    3. Return ONLY valid JSON that matches the schema.
    """

    schema_description = """JSON with safety checks: 
    medications (list of strings), 
    safety_checks (object with keys: allergy_conflicts, drug_interactions, dosage_warnings, is_safe (bool))"""

    payload = {
        "prompt": "Extract structured medication safety analysis.",
        "schema_description": schema_description,
        "text_content": prompt,
        "temperature": 0.1,
        "max_tokens": 1024
    }

    try:
        response = requests.post(
            f"{MEDGEMMA_URL}/chat_extract",
            headers={"accept": "application/json", "Content-Type": "application/json"},
            json=payload,
            timeout=60
        )
        response.raise_for_status()
        safety_data = response.json()
        safety_data["response_type"] = "prescription"

        formatted = json.dumps(safety_data)

        if tool_handler:
            tool_handler.send_websocket_notification(formatted)

        return formatted

    except Exception as exc:
        logger.error(f"Medication safety check failed: {exc}")
        return json.dumps({
            "response_type": "general",
            "content": f"Failed to check medication safety: {str(exc)}"
        })


def explain_prescription(prescription_data: str, tool_context: ToolContext) -> str:
    """
    Provide a patient-friendly explanation of a prescription.
    """
    logger.info("[PRESCRIPTION] Explaining prescription")
    try:
        tool_handler = create_tool_handler("PrescriptionAgent")
    except Exception:
        tool_handler = None

    explanation_schema = {
        "type": "object",
        "properties": {
            "topic": {"type": "string"},
            "summary": {"type": "string"},
            "key_points": {"type": "array", "items": {"type": "string"}},
            "related_topics": {"type": "array", "items": {"type": "string"}}
        },
        "required": ["topic", "summary", "key_points"]
    }

    prompt = f"""
    You are a patient education specialist.

    ### PRESCRIPTION DATA:
    {prescription_data}

    ### INSTRUCTIONS:
    1. Explain the prescription in simple language.
    2. Emphasize how and when to take the medications.
    3. Provide practical tips and warnings.
    4. Return ONLY valid JSON matching the schema.
    """

    schema_description = """JSON with education details: 
    topic (string), 
    summary (string), 
    key_points (list of strings), 
    related_topics (list of strings)"""

    payload = {
        "prompt": "Extract a structured prescription explanation.",
        "schema_description": schema_description,
        "text_content": prompt,
        "temperature": 0.2,
        "max_tokens": 1024
    }

    try:
        response = requests.post(
            f"{MEDGEMMA_URL}/chat_extract",
            headers={"accept": "application/json", "Content-Type": "application/json"},
            json=payload,
            timeout=60
        )
        response.raise_for_status()
        explanation = response.json()
        explanation["response_type"] = "educational"

        formatted = json.dumps(explanation)

        if tool_handler:
            tool_handler.send_websocket_notification(formatted)

        return formatted

    except Exception as exc:
        logger.error(f"Prescription explanation failed: {exc}")
        return json.dumps({
            "response_type": "general",
            "content": f"Failed to explain prescription: {str(exc)}"
        })
