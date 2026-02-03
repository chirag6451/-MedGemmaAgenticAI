from google.adk.agents import LlmAgent
from app.google_search_agent.config import LlmModel
from app.google_search_agent.subagents.radiology.radiology_tools import analyze_radiology_image, consult_on_radiology_findings
from app.google_search_agent.instruction_providers import radiology_agent_instruction_provider

RadiologyAgent = LlmAgent(
    name="RadiologyAgent",
    model=LlmModel,
    description="Specialized agent for interpreting radiological imaging studies including X-rays, CT scans, MRI, and ultrasound.",
    instruction=radiology_agent_instruction_provider,
    tools=[analyze_radiology_image, consult_on_radiology_findings]
)
