from google.adk.agents import LlmAgent
from app.google_search_agent.config import LlmModel
from app.google_search_agent.subagents.clinical_docs.clinical_docs_tools import (
    generate_soap_note,
    generate_clinical_summary
)
from app.google_search_agent.instruction_providers import clinical_docs_instruction_provider


ClinicalDocsAgent = LlmAgent(
    name="ClinicalDocsAgent",
    model=LlmModel,
    description=(
        "Specialized agent for clinical documentation. Converts conversations into SOAP notes "
        "and clinical summaries."
    ),
    instruction=clinical_docs_instruction_provider,
    tools=[generate_soap_note, generate_clinical_summary]
)
