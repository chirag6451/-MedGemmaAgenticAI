from google.adk.agents import LlmAgent
from app.google_search_agent.config import LlmModel
from app.google_search_agent.subagents.patient_education.patient_education_tools import (
    explain_diagnosis,
    explain_lab_results,
    explain_treatment_plan
)
from app.google_search_agent.instruction_providers import patient_education_instruction_provider


PatientEducationAgent = LlmAgent(
    name="PatientEducationAgent",
    model=LlmModel,
    description="Specialized agent for patient education. Explains medical information in simple language.",
    instruction=patient_education_instruction_provider,
    tools=[explain_diagnosis, explain_lab_results, explain_treatment_plan]
)
