from google.adk.agents import LlmAgent
from app.google_search_agent.config import LlmModel
from app.google_search_agent.subagents.prescription.prescription_tools import (
    generate_prescription,
    check_medication_safety,
    explain_prescription
)
from app.google_search_agent.instruction_providers import prescription_instruction_provider


PrescriptionAgent = LlmAgent(
    name="PrescriptionAgent",
    model=LlmModel,
    description="Specialized agent for prescription generation with medication safety checks.",
    instruction=prescription_instruction_provider,
    tools=[generate_prescription, check_medication_safety, explain_prescription]
)
