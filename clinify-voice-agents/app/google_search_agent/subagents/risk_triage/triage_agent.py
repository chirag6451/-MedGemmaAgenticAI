from google.adk.agents import LlmAgent
from app.google_search_agent.config import LlmModel
from app.google_search_agent.instruction_providers import triage_agent_instruction_provider
from .triage_tools import risk_triage_assessment

RiskTriageAgent = LlmAgent(
    name="RiskTriageAgent",
    model=LlmModel,
    description="Specialized agent for risk assessment and triage decisions. Combines symptoms, labs, and imaging to determine urgency and recommend appropriate care pathway.",
    instruction=triage_agent_instruction_provider,
    tools=[risk_triage_assessment]
)
