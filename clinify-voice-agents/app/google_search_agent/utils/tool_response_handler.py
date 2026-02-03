"""Tool response handler for direct WebSocket communication."""

import logging
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


class ToolResponseHandler:
    """Handles tool responses and WebSocket notifications."""
    
    def __init__(self, agent_name: str):
        self.agent_name = agent_name
        self._websocket = None
    
    def send_websocket_notification(
        self,
        message: str,
        cancel_llm_processing: bool = False,
        action_suggestions: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Send a notification to the WebSocket.
        
        Note: In the current ADK architecture, tool responses are returned
        through the normal tool return mechanism. This method is a placeholder
        for future direct WebSocket integration.
        
        Args:
            message: The message to send
            cancel_llm_processing: Whether to cancel LLM post-processing
            action_suggestions: Optional action suggestions for the UI
        """
        logger.info(f"[{self.agent_name}] Tool response: {message[:100]}...")
        if action_suggestions:
            logger.debug(f"[{self.agent_name}] Action suggestions: {action_suggestions}")


def create_tool_handler(agent_name: str) -> ToolResponseHandler:
    """Create a tool response handler for the specified agent."""
    return ToolResponseHandler(agent_name)
