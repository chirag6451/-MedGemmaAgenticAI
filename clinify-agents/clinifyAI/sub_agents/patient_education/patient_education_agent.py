from google.adk.agents import LlmAgent
from clinifyAI.config import LlmModel
from clinifyAI.sub_agents.patient_education.patient_education_tools import (
    explain_diagnosis,
    explain_lab_results,
    explain_treatment_plan
)
from clinifyAI.instruction_providers import patient_education_instruction_provider


PatientEducationAgent = LlmAgent(
    name="PatientEducationAgent",
    model=LlmModel,
    description="Specialized agent for patient education. Explains medical information in simple language.",
    instruction=patient_education_instruction_provider,
    tools=[explain_diagnosis, explain_lab_results, explain_treatment_plan]
)
