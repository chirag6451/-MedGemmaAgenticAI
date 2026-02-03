"""Response formatter for medical responses."""

import json
import logging
from typing import Any, Dict, Union

logger = logging.getLogger(__name__)


def format_medical_response(response: Union[str, Dict[str, Any]]) -> str:
    """
    Format a medical response for display.
    
    Args:
        response: The response to format (string or dict)
    
    Returns:
        Formatted response string
    """
    if isinstance(response, dict):
        return json.dumps(response)
    
    # If it's already a JSON string, return as-is
    if isinstance(response, str):
        try:
            # Validate it's valid JSON
            json.loads(response)
            return response
        except json.JSONDecodeError:
            # Not JSON, wrap in a general response structure
            return json.dumps({
                "response_type": "general",
                "content": response
            })
    
    return str(response)
