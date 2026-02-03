from google.adk.agents import LlmAgent
from clinifyAI.config import LlmModel
from clinifyAI.sub_agents.clinical_docs.clinical_docs_tools import (
    generate_soap_note,
    generate_clinical_summary
)
from clinifyAI.instruction_providers import clinical_docs_instruction_provider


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
