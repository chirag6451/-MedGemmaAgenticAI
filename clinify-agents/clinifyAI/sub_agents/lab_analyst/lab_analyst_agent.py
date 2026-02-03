from google.adk.agents import LlmAgent
from clinifyAI.config import LlmModel
from clinifyAI.sub_agents.lab_analyst.lab_analyst_tools import analyze_lab_report, consult_on_medical_findings
from clinifyAI.instruction_providers import lab_analyst_instruction_provider

LabAnalystAgent = LlmAgent(
    name="LabAnalystAgent",
    model=LlmModel,
    description="Specialized agent for analyzing medical reports, lab results, ECGs, and diagnostic images.",
    instruction=lab_analyst_instruction_provider,
    tools=[analyze_lab_report, consult_on_medical_findings]
)
