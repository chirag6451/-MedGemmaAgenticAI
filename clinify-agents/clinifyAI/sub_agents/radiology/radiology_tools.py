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

RADIOLOGY_ANALYSIS_URL = os.getenv("MEDGEMMA_URL", "http://localhost:8000") + "/chat_with_image_extract"


def analyze_radiology_image(
    prompt: str,
    image_b64: Optional[str] = None,
    tool_context: Optional[ToolContext] = None
) -> str:
    """
    Analyzes radiological images (X-rays, CT scans, MRI, Ultrasound, etc.).
    Specialized for imaging interpretation with focus on anatomical structures and pathology.
    
    Args:
        prompt: Specific instruction for the radiological analysis.
        image_b64: Manual image data if available.
        tool_context: ADK ToolContext.
    """
    try:
        tool_handler = create_tool_handler("RadiologyAgent")
    except Exception:
        tool_handler = None
    
    # 1. Get Patient Data for Prompt Enrichment
    patient_profile = agent_context_manager.get_context("PatientProfile").get("data", {})
    patient_name = patient_profile.get("full_name")
    
    if not patient_name and tool_handler:
        _, session_id, _ = tool_handler.get_current_user_and_session()
        patient_name = f"Session-Patient-{session_id}" if session_id else "Anonymous Patient"

    patient_summary = f"""
    Patient: {patient_name}
    Age/Gender: {patient_profile.get('age', 'N/A')} / {patient_profile.get('gender', 'N/A')}
    Clinical History: {', '.join(patient_profile.get('chronic_conditions', [])) or 'None reported'}
    Presenting Complaint: {patient_profile.get('chief_complaint', 'Not provided')}
    """
    
    # 2. Get Interaction History context
    history_str = ""
    try:
        if hasattr(tool_context, 'state') and "interaction_history" in tool_context.state:
            history = tool_context.state["interaction_history"][-4:]
            history_str = "\n".join([f"{'User' if m.get('role') == 'user' else 'AI'}: {m.get('content')[:100]}" for m in history])
    except Exception:
        pass

    # 3. Radiology-Specific Enhanced Prompt
    enhanced_prompt = f"""
    ### RADIOLOGICAL CASE BACKGROUND:
    {patient_summary}
    
    ### CLINICAL CONTEXT:
    {history_str}
    
    ### IMAGING ANALYSIS REQUEST:
    {prompt}
    
    ### RADIOLOGIST MISSION:
    You are a Board-Certified Radiologist performing a systematic image interpretation.
    
    1. **TECHNIQUE**: Identify imaging modality (X-ray/CT/MRI/US), body region, and projection/sequence.
    2. **SYSTEMATIC REVIEW**: 
       - For chest: Airways, Bones, Cardiac silhouette, Diaphragm, soft tissues, mediastinum
       - For MSK: Alignment, Bone density, Cartilage/joint space, Soft tissues
       - For abdomen: Solid organs, Hollow viscera, Vascular structures, Free fluid/air
    3. **FINDINGS**: Document all abnormalities with precise anatomical localization.
    4. **IMPRESSION**: Provide differential diagnosis ranked by probability.
    5. **RECOMMENDATIONS**: Suggest follow-up imaging or clinical correlation as needed.
    
    Use standard radiological terminology. Report in third-person professional tone.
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
        # Check cached radiology context
        try:
            radiology_ctx = agent_context_manager.get_context("RadiologyAgent")
            last_analysis = radiology_ctx.get("last_analysis")
            
            if not last_analysis and tool_context and hasattr(tool_context, 'state'):
                last_analysis = tool_context.state.get("last_radiology_analysis")

            if last_analysis:
                return json.dumps({
                    "response_type": "text",
                    "note": "No new imaging provided. Using analysis from the previously uploaded study.",
                    "previous_analysis": last_analysis
                })
        except Exception:
            pass

        error_response = json.dumps({"error": "No radiological image provided for analysis. Please upload an imaging study."})
        if tool_handler:
            tool_handler.send_websocket_notification(error_response, cancel_llm_processing=True)
        return error_response

    # Prepare multipart/form-data
    try:
        if "base64," in final_image_b64:
            final_image_b64 = final_image_b64.split("base64,")[1]
            
        image_bytes = base64.b64decode(final_image_b64)
        
        files = {
            'image': ('radiology_study.jpg', io.BytesIO(image_bytes), 'image/jpeg')
        }
        
        # Radiology-specific schema
        schema_desc = """JSON with radiological interpretation keys:
        - modality (str: X-Ray, CT, MRI, Ultrasound, Fluoroscopy)
        - body_region (str: anatomical region imaged)
        - technique (str: projection, contrast, sequence details)
        - findings (list of str: specific radiological observations with anatomical localization)
        - impression (str: primary radiological diagnosis/differential)
        - abnormalities (list of str: pathological findings identified)
        - severity (str: normal/mild/moderate/severe/critical)
        - recommendation (str: follow-up imaging or clinical correlation)
        - comparison (str: comparison with prior studies if available)
        - confidence_score (str: 0-100% or Low/Med/High)
        """
        
        data = {
            'prompt': enhanced_prompt,
            'schema_description': schema_desc,
            'temperature': '0.1',
            'max_tokens': '1024'
        }

        logger.info(f"POSTING to Radiology Analysis: {RADIOLOGY_ANALYSIS_URL}")
        response = requests.post(RADIOLOGY_ANALYSIS_URL, files=files, data=data, timeout=90)
        response.raise_for_status()
        
        analysis_result = response.json()
        
        # Normalize for Radiology UI Cards
        analysis_result["response_type"] = "radiology"
        analysis_result["modality"] = analysis_result.get("modality", "Imaging Study")
        analysis_result["body_region"] = analysis_result.get("body_region", "")
        analysis_result["technique"] = analysis_result.get("technique", "")
        analysis_result["impression"] = analysis_result.get("impression", "No radiological impression provided.")
        analysis_result["findings"] = analysis_result.get("findings", [])
        analysis_result["abnormalities"] = analysis_result.get("abnormalities", [])
        analysis_result["recommendation"] = analysis_result.get("recommendation", "")
        analysis_result["comparison"] = analysis_result.get("comparison", "No prior studies available for comparison.")
        analysis_result["confidence_score"] = analysis_result.get("confidence_score", "")
        
        formatted_response = json.dumps(analysis_result)
        
        # PERSISTENCE: Save to Memory and DB
        try:
            agent_context_manager.update_context("RadiologyAgent", { 
                "last_analysis": analysis_result,
                "modality": analysis_result.get("modality"),
                "body_region": analysis_result.get("body_region"),
                "impression": analysis_result.get("impression")
            })
            
            if tool_handler:
                user_id, session_id, _ = tool_handler.get_current_user_and_session()
                if session_id:
                    from clinifyAI.session import session_service
                    
                    async def update_db_session():
                        session = await session_service.get_session("clinifyAI", user_id, session_id)
                        if session:
                            state = session.state
                            state["last_radiology_analysis"] = analysis_result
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
            logger.warning(f"Failed to persist radiology context: {ctx_err}")

        if tool_handler:
            tool_handler.send_websocket_notification(
                formatted_response, 
                cancel_llm_processing=True,
                action_suggestions=_get_radiology_suggestions()
            )
            
        return formatted_response

    except Exception as e:
        logger.error(f"Radiology analysis failed: {str(e)}")
        return json.dumps({"error": f"Internal radiology analysis failure: {str(e)}"})


def consult_on_radiology_findings(query: str, tool_context: ToolContext) -> str:
    """
    Discuss or explain previous radiological findings without needing a re-upload.
    Use this when the user asks about fracture details, treatment options, or prognosis.
    """
    logger.info("============== DEBUG: RADIOLOGY CONSULT TOOL START ==============")
    try:
        tool_handler = create_tool_handler("RadiologyAgent")
    except Exception:
        tool_handler = None

    all_ctx = agent_context_manager.get_all_contexts()
    logger.info(f"DEBUG: Available Context Keys: {list(all_ctx.keys())}")
    
    # 1. Retrieve Cached Radiology Analysis
    radiology_ctx = agent_context_manager.get_context("RadiologyAgent")
    logger.info(f"DEBUG: RadiologyAgent Context Data: {radiology_ctx}")
    
    last_analysis = radiology_ctx.get("last_analysis")
    
    # Check DB/State Fallback
    if not last_analysis and tool_context and hasattr(tool_context, 'state'):
        logger.info(f"DEBUG: Checking ToolContext State object: {tool_context.state}")
        if isinstance(tool_context.state, dict):
            last_analysis = tool_context.state.get("last_radiology_analysis")
        elif hasattr(tool_context.state, "last_radiology_analysis"):
            last_analysis = tool_context.state.last_radiology_analysis
        elif hasattr(tool_context.state, "get"):
            last_analysis = tool_context.state.get("last_radiology_analysis")
            
        logger.info(f"DEBUG: Found in ToolContext State: {bool(last_analysis)}")

    if not last_analysis:
        logger.error("DEBUG: NO RADIOLOGY ANALYSIS FOUND IN CONTEXT OR STATE")
        return json.dumps({
            "error": "I don't have a recent radiological study to discuss. Please upload the imaging first."
        })

    logger.info(f"DEBUG: Using Radiology Analysis with findings: {len(last_analysis.get('findings', []))} items")

    # 2. Retrieve Patient Context
    patient_profile = agent_context_manager.get_context("PatientProfile").get("data", {})
    patient_name = patient_profile.get("full_name", "Patient")
    
    prompt = f"""
    You are a Board-Certified Radiologist providing consultation.
    
    ### PATIENT CONTEXT:
    Name: {patient_name}
    Age/Gender: {patient_profile.get('age', 'N/A')} / {patient_profile.get('gender', 'N/A')}
    Clinical History: {', '.join(patient_profile.get('chronic_conditions', []))}
    
    ### RADIOLOGICAL STUDY (GROUND TRUTH - DO NOT HALLUCINATE):
    Modality: {last_analysis.get('modality', 'Unknown')}
    Body Region: {last_analysis.get('body_region', 'N/A')}
    Technique: {last_analysis.get('technique', 'N/A')}
    Impression: {last_analysis.get('impression', 'N/A')}
    Findings: {json.dumps(last_analysis.get('findings', []))}
    Abnormalities: {json.dumps(last_analysis.get('abnormalities', []))}
    Comparison: {last_analysis.get('comparison', 'N/A')}
    
    ### CLINICAL QUESTION:
    "{query}"
    
    ### INSTRUCTION:
    Answer the clinical question based ONLY on the radiological findings above.
    Provide detailed radiological interpretation with clinical correlation.
    Use standard radiological terminology in professional third-person tone.
    """
    
    logger.info(f"DEBUG: FINAL PROMPT GENERATED:\n{prompt[:500]}...")
    
    # 3. Call MedGemma (Text Gen)
    MEDGEMMA_URL = os.getenv("MEDGEMMA_URL", "http://localhost:8000")
    
    try:
        schema_description = """JSON with keys: response_type (string), content (string)"""
        
        payload = {
            "prompt": "Extract a structured explanation from the radiological consultation.",
            "schema_description": schema_description,
            "text_content": prompt,
            "temperature": 0.2,
            "max_tokens": 512
        }
        
        response = requests.post(f"{MEDGEMMA_URL}/chat_extract", json=payload, timeout=45)
        response.raise_for_status()
        result = response.json()
        
        # Build structured response matching radiology card format
        structured_result = {
            "response_type": "radiology",
            "modality": last_analysis.get("modality", "Unknown"),
            "body_region": last_analysis.get("body_region", ""),
            "technique": last_analysis.get("technique", ""),
            "impression": last_analysis.get("impression", "N/A"),
            "findings": last_analysis.get("findings", []),
            "technical_observations": result.get("response") or result.get("content", ""),
            "abnormalities": last_analysis.get("abnormalities", []),
            "recommendation": last_analysis.get("recommendation", ""),
            "comparison": last_analysis.get("comparison", ""),
            "confidence_score": last_analysis.get("confidence_score", ""),
            "consultation_context": query
        }
        formatted = json.dumps(structured_result)
        
        if tool_handler:
            tool_handler.send_websocket_notification(
                formatted, 
                cancel_llm_processing=True,
                action_suggestions=_get_radiology_consult_suggestions()
            )
            
        return formatted

    except Exception as e:
        logger.error(f"Radiology consultation failed: {e}")
        return json.dumps({"error": f"Failed to generate radiological explanation: {str(e)}"})


def _get_radiology_suggestions() -> dict:
    return {"suggestions": [
        {
            "id": "explain_findings",
            "caption": "Explain these findings",
            "command": "explain these radiological findings in detail",
            "icon": "scan",
            "category": "radiology"
        },
        {
            "id": "fracture_details",
            "caption": "Fracture classification",
            "command": "provide detailed fracture classification and displacement assessment",
            "icon": "bone",
            "category": "radiology"
        },
        {
            "id": "treatment_plan",
            "caption": "Treatment recommendations",
            "command": "what are the treatment options based on these imaging findings",
            "icon": "stethoscope",
            "category": "radiology"
        }
    ]}


def _get_radiology_consult_suggestions() -> dict:
    return {"suggestions": [
        {
            "id": "surgical_indication",
            "caption": "Surgical indications",
            "command": "are there any surgical indications based on these findings",
            "icon": "scissors",
            "category": "radiology"
        },
        {
            "id": "follow_up_imaging",
            "caption": "Follow-up imaging",
            "command": "what follow-up imaging is recommended and when",
            "icon": "calendar",
            "category": "radiology"
        },
        {
            "id": "prognosis",
            "caption": "Prognosis & healing",
            "command": "what is the expected healing time and prognosis",
            "icon": "trending-up",
            "category": "radiology"
        },
        {
            "id": "complications",
            "caption": "Potential complications",
            "command": "what complications should be monitored for",
            "icon": "alert-triangle",
            "category": "radiology"
        }
    ]}
