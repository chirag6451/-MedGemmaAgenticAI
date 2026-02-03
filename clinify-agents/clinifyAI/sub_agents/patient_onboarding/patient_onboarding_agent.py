from google.adk.agents import LlmAgent
from clinifyAI.config import LlmModel
from clinifyAI.sub_agents.patient_onboarding.patient_onboarding_tools import update_patient_session_context

from clinifyAI.instruction_providers import patient_info_agent_instruction_provider

PatientInfoAgent = LlmAgent(
    name="PatientInfoAgent",
    model=LlmModel,
    description="Specialized agent for collecting and managing patient demographic and medical history information.",
    instruction=patient_info_agent_instruction_provider,
    tools=[update_patient_session_context]
)