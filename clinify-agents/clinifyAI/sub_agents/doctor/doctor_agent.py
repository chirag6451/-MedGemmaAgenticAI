from google.adk.agents import LlmAgent
from clinifyAI.config import LlmModel
from clinifyAI.sub_agents.doctor.general_physician_tools import general_physician_assessment
from clinifyAI.sub_agents.specialists.specialist_tools import medical_specialty_query, get_patient_clinical_data
from clinifyAI.sub_agents.lab_analyst.lab_analyst_tools import analyze_lab_report as analyze_medical_image

from clinifyAI.instruction_providers import doctor_agent_instruction_provider

DoctorAgent = LlmAgent(
    name="DoctorAgent",
    model=LlmModel,
    description="The primary medical intelligence of ClinifyAI. Handles general symptoms, specialist queries, and image analysis.",
    instruction=doctor_agent_instruction_provider,
    tools=[
       general_physician_assessment,
       medical_specialty_query,
       get_patient_clinical_data,
       analyze_medical_image
    ]   
)
