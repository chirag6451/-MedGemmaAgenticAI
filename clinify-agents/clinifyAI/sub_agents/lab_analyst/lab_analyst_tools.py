import logging
import json
import os
import requests
import io
import base64
import asyncio
from typing import Optional, Dict, Any
from google.adk.tools import ToolContext
from clinifyAI.context_manager import agent_context_manager
from clinifyAI.utils.tool_response_handler import create_tool_handler

logger = logging.getLogger(__name__)

# Config for Vision/Analysis API
MEDGEMMA_URL = os.getenv("MEDGEMMA_URL", "http://localhost:8000")
LAB_ANALYSIS_URL = f"{MEDGEMMA_URL}/chat_with_image_extract"

def analyze_lab_report(
    prompt: str,
    image_b64: Optional[str] = None,
    tool_context: Optional[ToolContext] = None
) -> str:
    """
    Analyzes medical images, lab reports, or diagnostic results (ECG, Blood reports, etc.).
    This is the PRIMARY tool for any visual data analysis.
    
    Args:
        prompt: Specific instruction for the analysis.
        image_b64: Manual image data if available.
        tool_context: ADK ToolContext.
    """
    try:
        tool_handler = create_tool_handler("LabAnalystAgent")
    except Exception:
        tool_handler = None
    
    # 1. Get Patient Data for Prompt Enrichment
    patient_profile = agent_context_manager.get_context("PatientProfile").get("data", {})
    patient_name = patient_profile.get("full_name")
    
    # Fallback to Session ID if patient name is missing
    if not patient_name and tool_handler:
        _, session_id, _ = tool_handler.get_current_user_and_session()
        patient_name = f"Session-Patient-{session_id}" if session_id else "Anonymous Patient"

    patient_summary = f"""
    Patient: {patient_name}
    Age/Gender: {patient_profile.get('age', 'N/A')} / {patient_profile.get('gender', 'N/A')}
    History: {', '.join(patient_profile.get('chronic_conditions', [])) or 'None reported'}
    Symptoms: {patient_profile.get('chief_complaint', 'Not provided')}
    """
    
    # 2. Get Interaction History context
    history_str = ""
    try:
        if hasattr(tool_context, 'state') and "interaction_history" in tool_context.state:
            history = tool_context.state["interaction_history"][-4:]
            history_str = "\n".join([f"{'User' if m.get('role') == 'user' else 'AI'}: {m.get('content')[:100]}" for m in history])
    except Exception:
        pass

    # 3. Enhance the Prompt
    enhanced_prompt = f"""
    ### CLINICAL CASE BACKGROUND:
    {patient_summary}
    
    ### PREVIOUS INTERACTION:
    {history_str}
    
    ### INSTRUCTION FOR ANALYSIS:
    {prompt}
    
    ### MISSION:
    Analyze the uploaded medical document/image with high clinical precision. 
    1. Identify all key findings and abnormalities.
    2. Correlate findings with the patient's symptoms and history.
    3. Provide a clear technical interpretation in a technical third-person tone.
    """

    # 4. Handle Image Data
    final_image_b64 = image_b64
    
    if not final_image_b64 and tool_context:
        try:
            if hasattr(tool_context, 'state') and "interaction_history" in tool_context.state:
                for msg in reversed(tool_context.state["interaction_history"]):
                    if msg.get("role") == "user" and "image" in msg:
                        final_image_b64 = msg["image"]
                        break
        except Exception as e:
            logger.warning(f"Failed to extract image from history: {e}")

    if not final_image_b64:
        # SMART CACHE FALLBACK (Memory & DB)
        try:
            # Check Shared Vision Context
            media_ctx = agent_context_manager.get_context("MediaProcessingAgent")
            last_analysis = media_ctx.get("last_analysis")
            
            # Check DB Context
            if not last_analysis and tool_context and hasattr(tool_context, 'state'):
                 last_analysis = tool_context.state.get("last_media_analysis")

            if last_analysis:
                return json.dumps({
                    "response_type": "text",
                    "note": "No new document provided. Using analysis from the previously uploaded report.",
                    "previous_analysis": last_analysis
                })
        except Exception:
            pass

        error_response = json.dumps({"error": "No image or document provided for analysis. Please upload a file."})
        if tool_handler:
             tool_handler.send_websocket_notification(error_response, cancel_llm_processing=True)
        return error_response

    # Prepare multipart/form-data
    try:
        if "base64," in final_image_b64:
            final_image_b64 = final_image_b64.split("base64,")[1]
            
        image_bytes = base64.b64decode(final_image_b64)
        
        files = {
            'image': ('medical_analysis.jpg', io.BytesIO(image_bytes), 'image/jpeg')
        }
        
        # Enhanced technical schema with structured lab values
        schema_desc = """JSON with technical clinical keys:
        - diagnosis (str: high-level clinical impression)
        - findings (list of str: specific technical observations e.g. "PR Interval: 160ms")
        - lab_values (list of objects: structured lab results with each object having:
            - test_name (str: name of the test e.g. "Fasting Glucose")
            - value (number or str: the measured value)
            - unit (str: unit of measurement e.g. "mg/dL")
            - reference_min (number: lower bound of normal range)
            - reference_max (number: upper bound of normal range)
            - status (str: "normal", "low", "high", "critical")
            - category (str: test category e.g. "Glucose", "Lipid Panel", "CBC", "Liver Function", "Kidney Function", "Thyroid", "Cardiac Markers")
        )
        - technical_observations (str: detailed clinical synthesis for a physician)
        - abnormalities (list of str: specific pathological findings)
        - severity (str: normal/routine/urgent/emergency)
        - modality (str: report/imaging type - use "LABORATORY REPORT" for lab reports)
        - recommendation (str: specific clinical next steps)
        - confidence_score (str: 0-100% or Low/Med/High)
        - report_date (str: date of the report if visible)
        - patient_info_from_report (str: any patient info visible on the report)
        """
        
        data = {
            'prompt': enhanced_prompt,
            'schema_description': schema_desc,
            'temperature': '0.1',
            'max_tokens': '1024'
        }

        logger.info(f"POSTING to Lab Analysis: {LAB_ANALYSIS_URL}")
        response = requests.post(LAB_ANALYSIS_URL, files=files, data=data, timeout=90)
        response.raise_for_status()
        
        analysis_result = response.json()
        
        # Normalize for Advanced UI Cards
        # Use lab_report type if it's a lab report, otherwise media
        modality = (analysis_result.get("modality") or "").upper()
        is_lab_report = "LAB" in modality or "BLOOD" in modality or "REPORT" in modality
        
        analysis_result["response_type"] = "lab_report" if is_lab_report else "media"
        analysis_result["impression"] = analysis_result.get("diagnosis", "No clinical impression provided.")
        analysis_result["findings"] = analysis_result.get("findings", [])
        analysis_result["lab_values"] = analysis_result.get("lab_values", [])
        analysis_result["technical_observations"] = analysis_result.get("technical_observations", "")
        analysis_result["abnormalities"] = analysis_result.get("abnormalities", [])
        analysis_result["recommendation"] = analysis_result.get("recommendation", "")
        analysis_result["confidence_score"] = analysis_result.get("confidence_score", "")
        analysis_result["report_date"] = analysis_result.get("report_date", "")
        analysis_result["patient_info_from_report"] = analysis_result.get("patient_info_from_report", "")
        
        formatted_response = json.dumps(analysis_result)
        
        # PERSISTENCE: Save to Memory and DB
        try:
            # Memory
            agent_context_manager.update_context("MediaProcessingAgent", { 
                "last_analysis": analysis_result,
                "modality": analysis_result.get("modality"),
                "impression": analysis_result.get("impression")
            })
            
            # DB Session Store
            if tool_handler:
                user_id, session_id, _ = tool_handler.get_current_user_and_session()
                if session_id:
                    from clinifyAI.session import session_service
                    
                    async def update_db_session():
                         session = await session_service.get_session("clinifyAI", user_id, session_id)
                         if session:
                             state = session.state
                             state["last_media_analysis"] = analysis_result
                             await session_service.create_session("clinifyAI", user_id, session_id, state)
                    
                    try:
                        loop = asyncio.get_event_loop()
                        if loop.is_running():
                             loop.create_task(update_db_session())
                        else:
                             asyncio.run(update_db_session())
                    except RuntimeError:
                         pass

        except Exception as ctx_err:
            logger.warning(f"Failed to persist lab context: {ctx_err}")

        if tool_handler:
            tool_handler.send_websocket_notification(
                formatted_response, 
                cancel_llm_processing=True,
                action_suggestions=_get_analysis_suggestions()
            )
            
        return formatted_response

    except Exception as e:
        logger.error(f"Lab analysis failed: {str(e)}")
        return json.dumps({"error": f"Internal lab analysis failure: {str(e)}"})


def consult_on_medical_findings(query: str, tool_context: ToolContext) -> str:
    """
    Discuss or explain previous findings from an image/report without needing a re-upload.
    Use this when the user asks "Explain this", "What does this mean", or next steps.
    """
    logger.info("============== DEBUG: CONSULT TOOL START ==============")
    try:
        tool_handler = create_tool_handler("LabAnalystAgent")
    except Exception:
        tool_handler = None

    # DEBUG: Print all global contexts
    all_ctx = agent_context_manager.get_all_contexts()
    logger.info(f"DEBUG: Available Context Keys: {list(all_ctx.keys())}")
    
    # 1. Retrieve Cached Analysis (Memory -> DB)
    # We still use "MediaProcessingAgent" key for backward compatibility/shared vision slot
    media_ctx = agent_context_manager.get_context("MediaProcessingAgent")
    logger.info(f"DEBUG: MediaProcessingAgent Context Data: {media_ctx}")
    
    last_analysis = media_ctx.get("last_analysis")
    
    # Check DB/State Fallback
    if not last_analysis and tool_context and hasattr(tool_context, 'state'):
         logger.info(f"DEBUG: Checking ToolContext State object: {tool_context.state}")
         # Attempt to access as dictionary or attribute
         if isinstance(tool_context.state, dict):
             last_analysis = tool_context.state.get("last_media_analysis")
         elif hasattr(tool_context.state, "last_media_analysis"):
             last_analysis = tool_context.state.last_media_analysis
         elif hasattr(tool_context.state, "get"): # Duck typing check
             last_analysis = tool_context.state.get("last_media_analysis")
             
         logger.info(f"DEBUG: Found in ToolContext State: {bool(last_analysis)}")

    if not last_analysis:
        logger.error("DEBUG: NO ANALYSIS FOUND IN CONTEXT OR STATE")
        return json.dumps({
            "error": "I don't have a recent analysis file to discuss. Please upload the report or image first."
        })

    logger.info(f"DEBUG: Using Analysis with findings: {len(last_analysis.get('findings', []))} items")

    # 2. Retrieve Patient Context
    patient_profile = agent_context_manager.get_context("PatientProfile").get("data", {})
    patient_name = patient_profile.get("full_name", "Patient")
    
    prompt = f"""
    You are a Specialist Clinical Consultant.
    
    ### PATIENT CONTEXT:
    Name: {patient_name}
    History: {', '.join(patient_profile.get('chronic_conditions', []))}
    
    ### GROUND TRUTH ANALYSIS (DO NOT HALLUCINATE):
    Modality: {last_analysis.get('modality', 'Unknown')}
    Impression: {last_analysis.get('impression', 'N/A')}
    Findings: {json.dumps(last_analysis.get('findings', []))}
    Technical Notes: {last_analysis.get('technical_observations', 'N/A')}
    
    ### USER QUESTION:
    "{query}"
    
    ### INSTRUCTION:
    Answer the user's question explicitly based on the ground truth above. 
    Explain the technical findings in professional detail.
    """
    
    # DEBUG: Print final prompt
    logger.info(f"DEBUG: FINAL PROMPT GENERATED:\n{prompt[:500]}...")
    
    # 3. Call MedGemma (Text Gen)
    
    try:
        schema_description = """JSON with keys: response_type (string), content (string)"""
        
        payload = {
            "prompt": "Extract a structured explanation from the medical findings consultation.",
            "schema_description": schema_description,
            "text_content": prompt,
            "temperature": 0.2,
            "max_tokens": 512
        }
        
        response = requests.post(f"{MEDGEMMA_URL}/chat_extract", json=payload, timeout=45)
        response.raise_for_status()
        result = response.json()
        
        # Build structured response matching media card format
        structured_result = {
            "response_type": "media",
            "modality": last_analysis.get("modality", "Unknown"),
            "impression": last_analysis.get("impression", "N/A"),
            "findings": last_analysis.get("findings", []),
            "technical_observations": result.get("response") or result.get("content", ""),
            "abnormalities": last_analysis.get("abnormalities", []),
            "recommendation": last_analysis.get("recommendation", ""),
            "confidence_score": last_analysis.get("confidence_score", ""),
            "consultation_context": query
        }
        formatted = json.dumps(structured_result)
        
        if tool_handler:
            tool_handler.send_websocket_notification(
                formatted, 
                cancel_llm_processing=True,
                action_suggestions=_get_consult_suggestions()
            )
            
        return formatted

    except Exception as e:
        logger.error(f"Consultation failed: {e}")
        return json.dumps({"error": f"Failed to generate explanation: {str(e)}"})


def _get_analysis_suggestions() -> dict:
    return {"suggestions": [
        {
            "id": "explain_findings",
            "caption": "Explain these findings",
            "command": "explain these findings in technical detail",
            "icon": "info",
            "category": "medical"
        },
        {
            "id": "next_steps",
            "caption": "Recommended next steps",
            "command": "what are the clinical next steps based on this report",
            "icon": "arrow-right",
            "category": "medical"
        }
    ]}


def _get_consult_suggestions() -> dict:
    return {"suggestions": [
        {
            "id": "treatment_options",
            "caption": "Treatment options",
            "command": "what are the treatment options for this condition",
            "icon": "pill",
            "category": "medical"
        },
        {
            "id": "prognosis",
            "caption": "Prognosis & outlook",
            "command": "what is the prognosis and expected recovery",
            "icon": "trending-up",
            "category": "medical"
        },
        {
            "id": "additional_tests",
            "caption": "Additional tests needed",
            "command": "are there any additional tests recommended",
            "icon": "clipboard-list",
            "category": "medical"
        }
    ]}
