from google.adk.agents import LlmAgent
from clinifyAI.config import LlmModel
from clinifyAI.sub_agents.prescription.prescription_tools import (
    generate_prescription,
    check_medication_safety,
    explain_prescription
)
from clinifyAI.instruction_providers import prescription_instruction_provider


PrescriptionAgent = LlmAgent(
    name="PrescriptionAgent",
    model=LlmModel,
    description="Specialized agent for prescription generation with medication safety checks.",
    instruction=prescription_instruction_provider,
    tools=[generate_prescription, check_medication_safety, explain_prescription]
)
