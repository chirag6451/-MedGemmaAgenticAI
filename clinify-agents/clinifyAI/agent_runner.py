#!/usr/bin/env python
"""
Agent runner module for the Appliview application.
Provides functions to run agents and handle streaming responses.
"""

import asyncio
import logging
import uuid
from typing import Dict, Any, Optional, AsyncGenerator

from google.adk.runners import Runner
from google.genai import types
from .session import session_service, bind_session_context, reset_session_context
from .root_agent import root_agent
from .sub_agents.doctor.doctor_agent import DoctorAgent
from .sub_agents.prescription.prescription_agent import PrescriptionAgent
from .sub_agents.clinical_docs.clinical_docs_agent import ClinicalDocsAgent
from .sub_agents.lab_analyst.lab_analyst_agent import LabAnalystAgent
from .sub_agents.radiology.radiology_agent import RadiologyAgent
from .sub_agents.risk_triage.triage_agent import RiskTriageAgent
from .sub_agents.patient_education.patient_education_agent import PatientEducationAgent
from .sub_agents.patient_onboarding.patient_onboarding_agent import PatientInfoAgent
from .utils.agent_names import get_agent_friendly_name

logger = logging.getLogger(__name__)

def _get_task_manager():
    """Lazy import of task manager to avoid circular imports."""
    try:
        from .utils.task_manager import get_task_manager
        return get_task_manager()
    except ImportError as e:
        logger.debug(f"Task manager not available: {e}")
        return None


def _filter_technical_details(response: str) -> str:
    """
    Filter out technical details from agent responses that shouldn't be shown to users.
    
    Args:
        response: The raw response from the agent
        
    Returns:
        str: Cleaned response without technical details
    """
    if not response or not isinstance(response, str):
        return response
    
    import re
    
    # List of technical patterns to filter out
    technical_patterns = [
        # Agent delegation patterns
        r'\[transfertoagent\([^)]*\)\]',
        r'\[transfer_to_agent\([^)]*\)\]',
        r'transfer_to_agent\([^)]*\)',
        r'transfertoagent\([^)]*\)',
        
        # Function call patterns
        r'\[function_call:[^]]*\]',
        r'\[tool_call:[^]]*\]',
        
        # Agent system messages
        r'\[agent:[^]]*\]',
        r'\[system:[^]]*\]',
        
        # Error traces that might leak through
        r'Traceback \(most recent call last\):.*',
        r'File "[^"]*", line \d+.*',
        
        # Other technical indicators
        r'agent_name=.*',
        r'session_id=.*',
        r'task_id=.*'
    ]
    
    # Apply filters
    filtered_response = response
    for pattern in technical_patterns:
        filtered_response = re.sub(pattern, '', filtered_response, flags=re.IGNORECASE | re.DOTALL)
    
    # Clean up extra whitespace and empty lines
    filtered_response = re.sub(r'\n\s*\n', '\n', filtered_response)
    filtered_response = filtered_response.strip()
    
    # If the response became empty after filtering, provide a fallback
    if not filtered_response or filtered_response.isspace():
        return "I'm working on your request. Please try rephrasing your query or contact support if you need assistance."
    
    return filtered_response


def _is_medical_query(query: Optional[str]) -> bool:
    """
    Determine if a query is medical-related and should bypass the LLM.
    
    Args:
        query: The user's query text
        
    Returns:
        bool: True if the query is medical-related
    """
    if not query:
        return False
    
    text = query.lower()
    
    # Medical keywords that indicate the query should go directly to MedGemma
    medical_keywords = [
        # Symptoms
        "pain", "ache", "aching", "hurt", "hurts", "hurting",
        "symptom", "symptoms", "fever", "cough", "coughing",
        "headache", "migraine", "nausea", "vomiting", "dizziness",
        "fatigue", "tired", "weakness", "swelling", "swollen",
        "bleeding", "blood", "bruise", "rash", "itching", "itchy",
        "numbness", "tingling", "burning", "stiffness",
        
        # Body parts (when mentioned with issues)
        "leg", "arm", "back", "neck", "chest", "stomach", "abdomen",
        "head", "throat", "ear", "eye", "nose", "mouth", "tooth",
        "knee", "ankle", "wrist", "shoulder", "hip", "spine",
        "heart", "lung", "liver", "kidney",
        
        # Medical conditions
        "disease", "condition", "disorder", "syndrome", "infection",
        "diabetes", "hypertension", "asthma", "arthritis", "cancer",
        "allergy", "allergic", "cold", "flu", "covid", "virus", "bacterial",
        
        # Medical actions
        "treatment", "treat", "cure", "diagnosis", "diagnose",
        "medication", "medicine", "drug", "prescription", "dose", "dosage",
        "surgery", "operation", "therapy", "vaccine", "vaccination",
        
        # Medical queries
        "doctor", "medical", "health", "healthy", "sick", "illness",
        "injury", "injured", "wound", "fracture", "broken",
        "cannot walk", "can't walk", "difficulty walking",
        "cannot breathe", "can't breathe", "breathing problem",
        "what is", "what are", "how to treat", "is it normal",
        
        # X-ray/imaging related
        "x-ray", "xray", "mri", "ct scan", "scan", "ultrasound", "imaging"
    ]
    
    for kw in medical_keywords:
        if kw in text:
            return True
    
    return False


def _route_agent(query: Optional[str]):
    """Route text-only queries to a sub-agent without LLM delegation."""
    if not query:
        return GeneralAgent

    text = query.lower()

    # Clinical documentation (SOAP) queries - route to ClinicalDocsAgent
    clinical_docs_keywords = [
        "soap", "soap note", "clinical documentation", "clinical summary",
        "document this", "create a note", "generate note", "ehr", "emr",
        "consultation note", "visit note", "progress note", "discharge summary",
        "the patient has", "patient presented", "patient reports", "patient complains",
        "chief complaint", "history of present illness", "physical exam",
        "assessment and plan", "follow up", "advised to", "has been taking",
        "diagnosed with", "treatment plan"
    ]
    for kw in clinical_docs_keywords:
        if kw in text:
            return ClinicalDocsAgent

    # Prescription/medication queries - route to PrescriptionAgent
    prescription_keywords = [
        "prescribe", "prescription", "medication", "medicine", "drug",
        "metformin", "aspirin", "ibuprofen", "paracetamol", "acetaminophen",
        "dosage", "dose", "side effect", "side effects", "take this",
        "how to take", "when to take", "drug interaction", "contraindication"
    ]
    for kw in prescription_keywords:
        if kw in text:
            return PrescriptionAgent

    patient_keywords = [
        "my record", "my records", "my report", "report",
        "lab result", "labs", "history", "medical history", "patient id"
    ]
    for kw in patient_keywords:
        if kw in text:
            return PatientAssistantAgent

    medical_keywords = [
        "pain", "ache", "symptom", "fever", "cough", "treatment", "diagnosis",
        "doctor", "injury", "swelling", "infection",
        "cannot walk", "can't walk", "leg", "arm", "headache", "nausea"
    ]
    for kw in medical_keywords:
        if kw in text:
            return DoctorAgent

    return GeneralAgent


async def run_agent(
    user_id: str,
    query: str,
    session_id: Optional[str] = None,
    app_name: str = "clinifyAI",
    previous_context: Optional[Dict[str, Any]] = None,
    retry_count: int = 0,
    max_retries: int = 2,
    message_data: Optional[Dict[str, Any]] = None,
    force_agent: Optional[str] = None
) -> Dict[str, Any]:
    """
    Run the agent with the given query and return the response.
    
    Args:
        user_id: The user ID
        query: The user's query
        session_id: Optional session ID. If not provided, a new session will be created
        app_name: The application name
        previous_context: Optional previous context
        retry_count: Current retry attempt (for internal use)
        max_retries: Maximum number of retry attempts
        message_data: Optional structured data (e.g. images) attached to the message
        force_agent: Optional agent name to force (bypasses routing)
        
    Returns:
        Dict[str, Any]: The agent response containing session_id, response, agent, etc.
    """
    # Generate unique task ID for this agent run
    task_id = f"agent_run_{uuid.uuid4().hex[:8]}"
    if retry_count > 0:
        task_id = f"{task_id}_retry_{retry_count}"
    task_manager = _get_task_manager()
    context_token = None
    
    try:
        # Get or create session
        if session_id:
            try:
                session = await session_service.get_session(
                    app_name=app_name,
                    user_id=user_id,
                    session_id=session_id
                )
            except Exception:
                # Session not found. Keep the provided session_id for routing so
                # tool notifications continue to target the correct open socket.
                logger.warning(
                    f"Session {session_id} not found for user {user_id} - creating backing session with provided id"
                )
                try:
                    # Create a backing session record using the provided session_id
                    session = await session_service.create_session(
                        app_name=app_name,
                        user_id=user_id,
                        session_id=session_id,
                        state={
                            "user_name": user_id,
                            "interaction_history": [],
                            "last_query": None,
                            "last_response": None,
                            "is_authenticated": False
                        }
                    )
                except Exception as create_err:
                    logger.error(f"Failed to create backing session for {session_id}: {create_err}")
                    # Fallback minimal session-like object to allow binding and progress
                    session = type("_TempSession", (), {"id": session_id, "state": {
                        "user_name": user_id,
                        "is_authenticated": False
                    }})()
        else:
            # Create new session
            session = await session_service.create_session(
                app_name=app_name,
                user_id=user_id,
                state={
                    "user_name": user_id,
                    "interaction_history": [],
                    "last_query": None,
                    "last_response": None,
                    "is_authenticated": False
                }
            )
            session_id = session.id
        
        # Bind session context for downstream tool calls
        try:
            context_token = bind_session_context(
                getattr(session, "user_id", user_id),
                session_id,
            )
        except Exception as ctx_error:
            logger.warning(f"Failed to bind session context: {ctx_error}")
        
        final_response = ""
        response_agent = root_agent.name

        # =============================================================
        # BYPASS LLM FOR IMAGES ONLY
        # Images must bypass LLM because LLM cannot pass binary data to tools.
        # Text queries go through LLM for routing, but tool responses go
        # directly to WebSocket (handled in the tools themselves).
        # =============================================================
        direct_response = None
        
        # Check if user is selecting analysis type for a pending image
        from clinifyAI.context_manager import agent_context_manager
        query_lower = (query or "").lower()
        pending_image = agent_context_manager.get_context("PendingImageUpload")
        
        if pending_image.get("image_b64") and not (message_data and message_data.get("image_b64")):
            # User is responding to image upload options
            if any(kw in query_lower for kw in ["radiology", "x-ray", "xray", "ct", "mri", "radiological"]):
                try:
                    from clinifyAI.sub_agents.radiology.radiology_tools import analyze_radiology_image
                    stored_image = pending_image["image_b64"]
                    prompt = query or "Analyze this radiological imaging study."
                    logger.info(f"[BYPASS] User selected radiology analysis for pending image")
                    direct_response = await asyncio.to_thread(
                        analyze_radiology_image,
                        prompt,
                        stored_image
                    )
                    response_agent = "RadiologyAgent"
                    agent_context_manager.clear_context("PendingImageUpload")
                except Exception as e:
                    logger.error(f"[BYPASS] Radiology analysis of pending image failed: {e}")
            elif any(kw in query_lower for kw in ["lab", "blood", "ecg", "report", "test"]):
                try:
                    from clinifyAI.sub_agents.lab_analyst.lab_analyst_tools import analyze_lab_report
                    stored_image = pending_image["image_b64"]
                    prompt = query or "Analyze this lab report or diagnostic image."
                    logger.info(f"[BYPASS] User selected lab analysis for pending image")
                    direct_response = await asyncio.to_thread(
                        analyze_lab_report,
                        prompt,
                        stored_image
                    )
                    response_agent = "LabAnalystAgent"
                    agent_context_manager.clear_context("PendingImageUpload")
                except Exception as e:
                    logger.error(f"[BYPASS] Lab analysis of pending image failed: {e}")
        
        # Check if this is an image upload - MUST bypass LLM
        has_image = False
        image_b64 = None
        if message_data and isinstance(message_data, dict):
            image_b64 = message_data.get("image_b64") or message_data.get("image_data_b64")
            has_image = bool(image_b64)
            if has_image:
                logger.info(f"[BYPASS] Image detected, length: {len(image_b64)}")
        
        # BYPASS PATH: Image processing - directly call MedGemma vision
        # (LLM cannot pass image data to tools, so we must bypass)
        if has_image:
            # Check if user specified analysis type in query
            query_lower = (query or "").lower()
            analysis_type = None
            
            if any(kw in query_lower for kw in ["radiology", "x-ray", "xray", "ct scan", "mri", "ultrasound", "imaging"]):
                analysis_type = "radiology"
            elif any(kw in query_lower for kw in ["lab", "blood", "ecg", "report", "test result"]):
                analysis_type = "lab"
            
            if analysis_type == "radiology":
                try:
                    from clinifyAI.sub_agents.radiology.radiology_tools import analyze_radiology_image
                    prompt = query or "Analyze this radiological imaging study."
                    logger.info(f"[BYPASS] Calling analyze_radiology_image directly")
                    direct_response = await asyncio.to_thread(
                        analyze_radiology_image,
                        prompt,
                        image_b64
                    )
                    response_agent = "RadiologyAgent"
                except Exception as direct_err:
                    logger.error(f"[BYPASS] Direct radiology analysis failed: {direct_err}")
            else:
                # Default to lab analysis (frontend should always send with type, this is fallback)
                try:
                    from clinifyAI.sub_agents.lab_analyst.lab_analyst_tools import analyze_lab_report
                    prompt = query or "Analyze this medical image."
                    logger.info(f"[BYPASS] Calling analyze_lab_report directly (default fallback)")
                    direct_response = await asyncio.to_thread(
                        analyze_lab_report,
                        prompt,
                        image_b64
                    )
                    response_agent = "LabAnalystAgent"
                except Exception as direct_err:
                    logger.error(f"[BYPASS] Direct lab analysis failed: {direct_err}")

        if direct_response is not None:
            final_response = direct_response
            logger.info(f"[BYPASS] Direct response received from {response_agent}, length: {len(final_response)}")
        else:
            # Text queries go through LLM for routing
            # Tool responses will be sent directly to WebSocket by the tools themselves
            
            # Check if a specific agent is forced (from bootstrap command selection)
            forced_agent_obj = None
            if force_agent:
                logger.info(f"[FORCE_AGENT] Forcing agent: {force_agent}")
                agent_map = {
                    "DoctorAgent": DoctorAgent,
                    "PrescriptionAgent": PrescriptionAgent,
                    "ClinicalDocsAgent": ClinicalDocsAgent,
                    "RiskTriageAgent": RiskTriageAgent,
                    "TriageAgent": RiskTriageAgent,
                    "RadiologyAgent": RadiologyAgent,
                    "PatientEducationAgent": PatientEducationAgent,
                    "LabAnalystAgent": LabAnalystAgent,
                    "PatientInfoAgent": PatientInfoAgent,
                }
                forced_agent_obj = agent_map.get(force_agent)
                if forced_agent_obj:
                    response_agent = force_agent
                    logger.info(f"[FORCE_AGENT] Using forced agent: {force_agent}")
            
            # Get or create runner with forced agent or root_agent
            target_agent = forced_agent_obj or root_agent
            runner = await session_service.get_runner(app_name=app_name)
            if not runner or forced_agent_obj:
                runner = await session_service.create_runner(app_name=app_name, agent=target_agent)

            # Create message with query
            content = session_service.create_message(content=query, data=message_data)

            # Create cancellable agent task
            async def agent_processing_task():
                nonlocal response_agent
                final_response = ""
                tool_response_text = ""

                # Run the agent with async streaming
                async for event in runner.run_async(
                    user_id=user_id,
                    session_id=session_id,
                    new_message=content
                ):
                    # Check for cancellation during processing
                    if asyncio.current_task().cancelled():
                        logger.info(f"🛑 Agent task {task_id} was cancelled during LLM processing")
                        raise asyncio.CancelledError("Agent processing was cancelled")

                    if hasattr(event, "get_function_responses"):
                        for function_response in event.get_function_responses() or []:
                            response_payload = function_response.response or {}
                            if isinstance(response_payload, dict):
                                tool_response_text = (
                                    response_payload.get("result")
                                    or response_payload.get("response")
                                    or response_payload.get("status")
                                    or tool_response_text
                                )
                            elif response_payload:
                                tool_response_text = str(response_payload)
                            if tool_response_text:
                                response_agent = getattr(event, "author", response_agent)

                    if hasattr(event, 'content') and event.content:
                        # Get the response text and accumulate it
                        if isinstance(event.content, types.Content) and event.content.parts:
                            for part in event.content.parts:
                                if hasattr(part, 'text') and part.text:
                                    # Accumulate the response text instead of overwriting
                                    final_response += part.text
                                    response_agent = getattr(event, "author", response_agent)
                                elif getattr(part, "function_response", None):
                                    response_payload = part.function_response.response or {}
                                    if isinstance(response_payload, dict):
                                        tool_response_text = (
                                            response_payload.get("result")
                                            or response_payload.get("response")
                                            or response_payload.get("status")
                                            or tool_response_text
                                        )
                                    elif response_payload:
                                        tool_response_text = str(response_payload)
                                    if tool_response_text:
                                        response_agent = getattr(event, "author", response_agent)
                        elif isinstance(event.content, str):
                            # Accumulate string content instead of overwriting
                            final_response += event.content
                            response_agent = getattr(event, "author", response_agent)

                return final_response or tool_response_text

            # Create asyncio task and register with task manager
            processing_task = asyncio.create_task(agent_processing_task())

            if task_manager:
                task_manager.register_task(
                    task_id,
                    session_id,
                    user_id,
                    processing_task,
                    f"Agent processing: {query[:50]}..."
                )

            try:
                # Wait for agent processing (can be cancelled)
                final_response = await processing_task
                logger.info(f"✅ Agent task {task_id} completed successfully")

            except asyncio.CancelledError:
                logger.info(f"🛑 Agent task {task_id} was cancelled")
                # Return user-friendly completion message since API response was already sent
                final_response = ""

            finally:
                # Always unregister the task
                if task_manager:
                    task_manager.unregister_task(task_id)
        
        # Extract response from result (no fallback string)
        response_text = final_response or ""
        
        logger.info(f"[AGENT DEBUG] Response from agent: {response_text[:300]}")
        logger.info(f"[AGENT DEBUG] Response type: {type(response_text)}")
        logger.info(f"[AGENT DEBUG] Response length: {len(response_text)}")
        
        # If task was cancelled, return simple response without suggestions
        if "Thank you for your patience" in response_text:
            logger.info(f"🛑 Agent task was cancelled, returning simple response without suggestions")
            return {
                "session_id": session_id,
                "response": response_text,
                "formatted_response": response_text,
                "agent": get_agent_friendly_name(response_agent),
                "is_authenticated": False,
                "user_name": user_id,
                "role": "",
                "action_suggestions": {"suggestions": []},
                "login_failed": False,
                "login_error": None,
                "login_error_code": 0,
                "login_error_type": "",
                "task_id": task_id
            }
        
    except Exception as e:
        import traceback
        logger.error(f"Error running agent: {str(e)}")
        logger.error(traceback.format_exc())
        
        # Unregister task on error
        if task_manager:
            task_manager.unregister_task(task_id)
        
        # Even if agent fails, save the user query to maintain history
        try:
            from clinifyAI.session import add_user_query_to_history
            await add_user_query_to_history(
                session_service=session_service,
                app_name=app_name,
                user_id=user_id,
                session_id=session_id,
                query=query
            )
        except Exception as save_error:
            logger.error(f"Failed to save user query during error handling: {save_error}")
        
        # Check if this is a retryable error and we haven't exceeded max retries
        if retry_count < max_retries and _is_retryable_error(e):
            logger.warning(f"Retryable error occurred (attempt {retry_count + 1}/{max_retries + 1}): {str(e)}")
            
            # Calculate delay with exponential backoff (1s, 2s, 4s, etc.)
            delay = 2 ** retry_count
            logger.info(f"Waiting {delay}s before retry...")
            await asyncio.sleep(delay)
            
            # Retry the request
            return await run_agent(
                user_id=user_id,
                query=query,
                session_id=session_id,
                app_name=app_name,
                previous_context=previous_context,
                retry_count=retry_count + 1,
                max_retries=max_retries
            )
        
        # Handle different types of errors with user-friendly messages
        error_response = _handle_agent_error(e, query, user_id, session_id, task_id, retry_count, max_retries)
        logger.error(f"Error running agent: {str(e)}")
        return error_response
    
    finally:
        if context_token:
            try:
                reset_session_context(context_token)
            except Exception as ctx_reset_error:
                logger.warning(f"Failed to reset session context: {ctx_reset_error}")
    
    # Update session state (moved outside try/except so it always executes for successful runs)
    try:
        session = await session_service.get_session(
            app_name=app_name,
            user_id=user_id,
            session_id=session_id
        )
        state = session.state
        state["last_query"] = query
        state["last_response"] = response_text
        
        # Add to interaction history
        interaction_history = state.get("interaction_history", [])
        interaction_history.append({
            "role": "user",
            "content": query,
            "timestamp": asyncio.get_event_loop().time()
        })
        interaction_history.append({
            "role": "agent", 
            "agent_name": root_agent.name,
            "content": response_text,
            "timestamp": asyncio.get_event_loop().time()
        })
        state["interaction_history"] = interaction_history
        
        # Update session
        await session_service.create_session(
            app_name=app_name,
            user_id=user_id,
            session_id=session_id,
            state=state
        )
    except Exception as session_error:
        logger.error(f"Failed to update session state: {session_error}")
        # Use fallback state if session update fails
        state = {
            "is_authenticated": False,
            "user_name": user_id,
            "role": ""
        }
    
    # Return result without suggestions or complex formatting
    return {
        "session_id": session_id,
        "response": response_text,
        "formatted_response": response_text,
        "agent": get_agent_friendly_name(response_agent),
        "is_authenticated": state.get("is_authenticated", False),
        "user_name": state.get("user_name", user_id),
        "role": state.get("role", ""),
        "action_suggestions": {"suggestions": []},
        "login_failed": False,
        "login_error": None,
        "login_error_code": 0,
        "login_error_type": "",
        "task_id": task_id
    }


async def stream_agent_response(
    user_id: str,
    query: str,
    session_id: Optional[str] = None,
    app_name: str = "clinifyAI"
) -> AsyncGenerator[Dict[str, Any], None]:
    """
    Stream agent responses.
    
    Args:
        user_id: The user ID
        query: The user's query
        session_id: Optional session ID
        app_name: The application name
        
    Yields:
        Dict[str, Any]: Streaming response chunks
    """
    try:
        # For now, just run the agent and yield the complete response
        # This can be enhanced later for true streaming
        result = await run_agent(
            user_id=user_id,
            query=query,
            session_id=session_id,
            app_name=app_name
        )
        
        yield {
            "type": "response",
            "session_id": result["session_id"],
            "response": result["response"],
            "formatted_response": result.get("formatted_response"),
            "agent": result["agent"],
            "is_authenticated": result.get("is_authenticated", False),
            "stream_complete": True
        }
        
    except Exception as e:
        logger.error(f"Error streaming agent response: {str(e)}")
        yield {
            "type": "error",
            "error": str(e)
        } 

def _handle_agent_error(error: Exception, query: str, user_id: str, session_id: str, task_id: str, *args, **kwargs) -> Dict[str, Any]:
    """Handle agent errors with simple, user-friendly messages."""
    error_str = str(error).lower()
    error_type = type(error).__name__
    
    if any(term in error_str for term in ["agent", "not found", "delegation", "transfer"]):
        msg = "🤖 **Service Issue**\n\nI'm having trouble connecting to the right specialist for your request. Please try again."
        error_type = "delegation"
    elif any(term in error_str for term in ["connection", "network", "unreachable", "httpx"]):
        msg = "🌐 **Connection Issue**\n\nUnable to connect to the service. Please check your internet connection."
        error_type = "connection"
    elif "timeout" in error_str or "timeouterror" in error_type.lower():
        msg = "⏱️ **Request Timeout**\n\nThe request took too long. Please try again."
        error_type = "timeout"
    else:
        msg = "❌ **Unexpected Error**\n\nSomething went wrong while processing your request. Please try again."
        error_type = "generic"

    return {
        "session_id": session_id,
        "response": msg,
        "formatted_response": msg,
        "agent": "error_handler",
        "is_authenticated": False,
        "action_suggestions": {"suggestions": []},
        "error_type": error_type,
        "task_id": task_id
    }


def _handle_litellm_error(error: Exception, query: str, user_id: str, session_id: str, task_id: str) -> Dict[str, Any]:
    """Handle model errors with simple messages."""
    msg = "🤖 **AI Processing Error**\n\nThe AI model encountered an issue understanding your request. Let's try a different approach."
    
    return {
        "session_id": session_id,
        "response": msg,
        "formatted_response": msg,
        "agent": "error_handler",
        "is_authenticated": False,
        "action_suggestions": {"suggestions": []},
        "error_type": "litellm",
        "task_id": task_id
    }





def _is_retryable_error(error: Exception) -> bool:
    """
    Determine if an error is retryable (transient) or permanent.
    
    Args:
        error: The exception to check
        
    Returns:
        bool: True if the error is retryable, False otherwise
    """
    error_str = str(error).lower()
    
    # Retryable LiteLLM/OpenRouter errors
    retryable_patterns = [
        "timeout",
        "rate limit",
        "server error",
        "service unavailable",
        "bad gateway",
        "gateway timeout", 
        "connection error",
        "network error",
        "temporary failure",
        "try again",
        "parameters are missing"  # Sometimes this is a transient model issue
    ]
    
    # Check if any retryable pattern matches
    for pattern in retryable_patterns:
        if pattern in error_str:
            return True
    
    # Check for specific HTTP status codes that are retryable
    if "502" in error_str or "503" in error_str or "504" in error_str:
        return True
    
    return False 
