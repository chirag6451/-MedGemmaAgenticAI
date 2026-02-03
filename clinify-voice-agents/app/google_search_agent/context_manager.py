"""Context manager for sharing state between agents."""

import logging
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


class AgentContextManager:
    """Manages shared context between agents."""
    
    def __init__(self):
        self._contexts: Dict[str, Dict[str, Any]] = {}
        self._api_responses: Dict[str, Dict[str, Any]] = {}
    
    def get_context(self, agent_name: str) -> Dict[str, Any]:
        """Get context for a specific agent."""
        return self._contexts.get(agent_name, {})
    
    def update_context(self, agent_name: str, data: Dict[str, Any]) -> None:
        """Update context for a specific agent."""
        if agent_name not in self._contexts:
            self._contexts[agent_name] = {}
        self._contexts[agent_name].update(data)
        logger.debug(f"Updated context for {agent_name}: {list(data.keys())}")
    
    def store_api_response(self, agent_name: str, response_type: str, data: Any) -> None:
        """Store an API response for later retrieval."""
        if agent_name not in self._api_responses:
            self._api_responses[agent_name] = {}
        self._api_responses[agent_name][response_type] = data
        logger.debug(f"Stored API response for {agent_name}/{response_type}")
    
    def get_api_response(self, agent_name: str, response_type: str) -> Optional[Any]:
        """Retrieve a stored API response."""
        return self._api_responses.get(agent_name, {}).get(response_type)
    
    def clear_context(self, agent_name: Optional[str] = None) -> None:
        """Clear context for a specific agent or all agents."""
        if agent_name:
            self._contexts.pop(agent_name, None)
            self._api_responses.pop(agent_name, None)
        else:
            self._contexts.clear()
            self._api_responses.clear()


# Global singleton instance
agent_context_manager = AgentContextManager()
