import logging
import requests
import os
from typing import Optional
from dotenv import load_dotenv
from google.adk.tools import ToolContext

# Initialize environment and logging
load_dotenv()
MEDGEMMA_URL = os.getenv("MEDGEMMA_URL", "http://localhost:8000")
MEDGEMMA_TIMEOUT = int(os.getenv("MEDGEMMA_TIMEOUT", "60"))

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def medical_query(query: str, tool_context: ToolContext) -> str:
    """
    This tool is used to get medical query from MedGemma API.
    It provides detailed information about medical conditions, symptoms, and treatments.
    
    Args:
        query: The medical question or query from the user
        tool_context: ADK ToolContext for session state management
    
    IMPORTANT: This tool sends responses directly to WebSocket, bypassing LLM post-processing.
    """
    logger.info(f"Executing medical_query: {query[:50]}...")
    
    # Get session context from ToolContext
    session_id = None
    user_id = None
    conversation_history = []
    
    try:
        # Access session state from ToolContext
        session_id = tool_context.session.id if hasattr(tool_context, 'session') else None
        user_id = tool_context.state.get("user_id") if hasattr(tool_context, 'state') else None
        
        # Get conversation history from state for context
        conversation_history = tool_context.state.get("medical_conversation_history", [])
        
        logger.info(f"[MEDICAL_QUERY] Session: {session_id}, User: {user_id}, History items: {len(conversation_history)}")
    except Exception as ctx_err:
        logger.warning(f"Could not access ToolContext: {ctx_err}")
    
    # Initialize tool response handler for direct WebSocket delivery
    try:
        from clinifyAI.utils.tool_response_handler import create_tool_handler
        tool_handler = create_tool_handler("DoctorAgent")
    except Exception as handler_err:
        logger.warning(f"Could not initialize tool handler: {handler_err}")
        tool_handler = None
    
    try:
        # Build prompt with conversation history for context following Agentic flow
        history_text = ""
        if conversation_history:
            # Include recent conversation history for context (last 10 items = 5 Q&A pairs)
            recent_history = conversation_history[-10:]
            history_text = "\n".join([
                f"{'User' if i % 2 == 0 else 'Assistant'}: {item}"
                for i, item in enumerate(recent_history)
            ])
            logger.info(f"[MEDICAL_QUERY] Including {len(recent_history)} history items for context")

        prompt_with_context = f"""### AGENTIC GUIDED CLINICAL FLOW
You are a General Medicine consultant. Follow this exact flow:

1. **OBSERVE**: Parse symptoms, clinical signals, and terminology from the query. Identify missing context.
2. **REASON**: Identify possible clinical patterns (suspected patterns), assess risk signal (low/moderate/high), and identify specifically what information is missing.
3. **DECIDE NEXT ACTION**: Choose one:
   - ASK_FOLLOW_UP: If critical info is missing to even narrow it down.
   - REQUEST_LABS: If a specific test is needed.
   - PROCEED_TO_EXPLANATION: If enough info exists to provide a summary.
   - ESCALATE: If emergency "Red Flags" are detected.

### PREVIOUS CONVERSATION:
{history_text if history_text else 'None'}

### CURRENT QUESTION: {query}

Please provide your response in the following format:
**INTERNAL REASONING** (Hidden focus):
- Suspected Patterns: [patterns]
- Risk Level: [level]
- Missing Info: [list]

**CLINICAL OUTCOME**:
[Provide a targeted follow-up question if ASK_FOLLOW_UP/REQUEST_LABS, or a safe, role-specific clinical summary and next steps if PROCEED_TO_EXPLANATION. Always include safety disclaimers.]"""
        
        payload = {
            "prompt": prompt_with_context,
            "temperature": 0.2,
            "max_tokens": 500,
            "top_p": 0.95,
            "stream": False  # Synchronous response for tool use
        }
        
        # Define the clinical assessment schema for extraction
        schema_description = """JSON with keys: 
        suspected_patterns (list of str), 
        risk_signal (str: low/moderate/high/emergency),
        clinical_findings (list of str detailing symptoms and severity),
        missing_details (list of str: specific info needed),
        red_flags (list of str: any urgent warning signs),
        decision (str: ASK_FOLLOW_UP/REQUEST_LABS/PROCEED),
        recommended_follow_up (str: the single most important next question for the patient),
        suggested_answers (list of str: 3-5 probable short answers for the follow-up question),
        clinical_summary (str: technical assessment)"""
        
        extract_payload = {
            "prompt": "Analyze these medical symptoms and extract a structured clinical assessment.",
            "schema_description": schema_description,
            "text_content": query,
            "temperature": 0.1,
            "max_tokens": 1024
        }
        
        logger.info(f"[MEDICAL_EXTRACT] Attempting structured extraction for query: {query[:50]}...")
        
        try:
            response = requests.post(
                f"{MEDGEMMA_URL}/chat_extract",
                headers={"accept": "application/json", "Content-Type": "application/json"},
                json=extract_payload,
                timeout=MEDGEMMA_TIMEOUT
            )
            response.raise_for_status()
            medical_response_data = response.json()
            
            # Map suggested answers to action buttons
            suggested_answers = medical_response_data.get("suggested_answers", [])
            
            if not suggested_answers:
                follow_up = medical_response_data.get("recommended_follow_up", "").lower()
                if any(word in follow_up for word in ["how long", "duration", "since"]):
                    suggested_answers = ["Just today", "A few days", "Over a week", "Months"]
                elif any(word in follow_up for word in ["better", "worse", "change"]):
                    suggested_answers = ["Getting worse", "Getting better", "Staying same"]
                elif any(word in follow_up for word in ["pain", "severe", "intensity"]):
                    suggested_answers = ["Mild", "Moderate", "Severe", "Unbearable"]
                elif any(word in follow_up for word in ["often", "frequently", "constant"]):
                    suggested_answers = ["Constant", "Intermittent", "Occasional"]

            action_suggestions = {
                "suggestions": [
                    {"id": f"choice_{i}", "caption": choice, "command": choice}
                    for i, choice in enumerate(suggested_answers)
                ]
            } if suggested_answers else _get_medical_suggestions(query)

            medical_response = json.dumps(medical_response_data)
            logger.info(f"[MEDICAL_EXTRACT] Success: Structured data retrieved")
            
        except Exception as extract_err:
            logger.warning(f"Structured extraction failed, falling back to standard chat: {extract_err}")
            # FALLBACK to standard chat
            chat_payload = {
                "prompt": f"You are a medical consultant. Provide a structured clinical assessment for this query: {query}",
                "temperature": 0.2,
                "max_tokens": 800,
                "stream": False
            }
            response = requests.post(
                f"{MEDGEMMA_URL}/chat",
                headers={"accept": "application/json", "Content-Type": "application/json"},
                json=chat_payload,
                timeout=MEDGEMMA_TIMEOUT
            )
            response.raise_for_status()
            result = response.json()
            medical_response = result.get("response", result.get("text", str(result)))
            action_suggestions = _get_medical_suggestions(query)

        # Format the response (standard or premium template)
        from clinifyAI.utils.response_formatter import format_medical_response
        medical_response = format_medical_response(medical_response)
        
        # Send response directly to WebSocket, bypassing LLM
        if tool_handler and medical_response:
            logger.info(f"[MEDICAL_QUERY] Sending formatted response directly to WebSocket")
            tool_handler.send_websocket_notification(
                medical_response,
                cancel_llm_processing=True,
                action_suggestions=action_suggestions
            )
        
        return medical_response
            
    except Exception as e:
        logger.error(f"Error in medical_query: {str(e)}")
        error_msg = f"NOTE: The medical knowledge base is currently taking longer than expected to respond. Please use your internal clinical reasoning and the 'Agentic Guided Flow' to provide the best possible assessment based on common medical patterns."
        
        # Don't cancel LLM processing on knowledge base error
        if tool_handler:
            tool_handler.send_websocket_notification(
                error_msg,
                cancel_llm_processing=False
            )
        
        return error_msg


def _get_medical_suggestions(query: str) -> dict:
    """Generate contextual medical suggestions based on the query."""
    query_lower = query.lower()
    
    suggestions = []
    
    # Add relevant follow-up suggestions based on query content
    if any(word in query_lower for word in ["pain", "ache", "hurt"]):
        suggestions.append({
            "id": "treatment_options",
            "caption": "What are the treatment options?",
            "command": "what are possible treatments",
            "icon": "pill",
            "icon_display": "💊 Treatments",
            "priority": 1,
            "category": "medical"
        })
    
    if any(word in query_lower for word in ["symptom", "symptoms"]):
        suggestions.append({
            "id": "causes",
            "caption": "What could be causing this?",
            "command": "what are the possible causes",
            "icon": "search",
            "icon_display": "🔍 Causes",
            "priority": 1,
            "category": "medical"
        })
    
    # Always add these common suggestions
    suggestions.extend([
        {
            "id": "when_to_see_doctor",
            "caption": "When should I see a doctor?",
            "command": "when should I see a doctor for this",
            "icon": "user-md",
            "icon_display": "👨‍⚕️ Doctor",
            "priority": 2,
            "category": "medical"
        },
        {
            "id": "home_remedies",
            "caption": "Are there home remedies?",
            "command": "what home remedies can help",
            "icon": "home",
            "icon_display": "🏠 Home Care",
            "priority": 3,
            "category": "medical"
        }
    ])
    
    return {"suggestions": suggestions[:4]}  # Limit to 4 suggestions
    