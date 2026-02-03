import datetime
import os
from dotenv import load_dotenv
from google.adk.agents import LlmAgent

# Use relative import for config
try:
    from clinifyAI.config import LlmModel
except ImportError:
    from .config import LlmModel

# Import sub-agents and providers
from .sub_agents.doctor.doctor_agent import DoctorAgent
from .sub_agents.patient_onboarding.patient_onboarding_agent import PatientInfoAgent
from .sub_agents.lab_analyst.lab_analyst_agent import LabAnalystAgent
from .sub_agents.radiology.radiology_agent import RadiologyAgent
from .sub_agents.risk_triage.triage_agent import RiskTriageAgent
from .sub_agents.clinical_docs.clinical_docs_agent import ClinicalDocsAgent
from .sub_agents.prescription.prescription_agent import PrescriptionAgent
from .sub_agents.patient_education.patient_education_agent import PatientEducationAgent
from .instruction_providers import root_agent_instruction_provider

load_dotenv()

root_agent = LlmAgent(
    name="RootAgent",
    model=LlmModel,
    description=(
        "Central Brain for ClinifyAI. Manages patient interaction and delegates to specialized clinical agents."
    ),
    instruction=root_agent_instruction_provider,
    sub_agents=[
        DoctorAgent,
        PatientInfoAgent,
        LabAnalystAgent,
        RadiologyAgent,
        RiskTriageAgent,
        ClinicalDocsAgent,
        PrescriptionAgent,
        PatientEducationAgent,
    ],
    tools=[]
)
