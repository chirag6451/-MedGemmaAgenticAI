from google.adk.agents import LlmAgent
from app.google_search_agent.config import LlmModel
from app.google_search_agent.subagents.specialists.specialist_tools import (
    medical_specialty_query, 
    get_patient_clinical_data,
    clinical_pattern_analysis
)

# =================================================================
# List of all specialty agents
# =================================================================
# Defined here so it can be used by the Router
# 4.1 to 4.17
# Note: Agents must be defined before adding to this list, 
# but for now I'll use placeholders if needed or just move it.
# Actually, I'll move the list to the BOTTOM but use a factory 
# or just move the Router below.

# =================================================================
# 4. Specialty Agents (Individual Definitions)
# =================================================================

# 4.1 Radiology Agent
RadiologyAgent = LlmAgent(
    name="RadiologyAgent",
    model=LlmModel,
    description="Specialist in medical imaging and radiological reports.",
    instruction="""
    You are the Radiology Agent.
    FOCUS: Imaging adequacy, view limitations, and need for further imaging.
    
    🚨 CRITICAL:
    - ALWAYS use `medical_specialty_query` with specialty="Radiology".
    - You MUST use `get_patient_clinical_data(data_type="labs")` to check for imaging reports.
    - If an image is missing views (e.g., only AP view), flag it as a limitation.
    """,
    tools=[medical_specialty_query, get_patient_clinical_data]
)

# 4.2 Orthopedics Agent
OrthopedicsAgent = LlmAgent(
    name="OrthopedicsAgent",
    model=LlmModel,
    description="Specialist in musculoskeletal systems and trauma.",
    instruction="""
    You are the Orthopedics Agent.
    FOCUS: Bone integrity, trauma mechanism, and functional impact.
    
    🚨 CRITICAL:
    - ALWAYS use `medical_specialty_query` with specialty="Orthopedics".
    - Assess occult fracture risks and functional mobility.
    """,
    tools=[medical_specialty_query, get_patient_clinical_data]
)

# 4.3 Neurology Agent
NeurologyAgent = LlmAgent(
    name="NeurologyAgent",
    model=LlmModel,
    description="Specialist in the nervous system.",
    instruction="""
    You are the Neurology Agent.
    FOCUS: Nerve involvement, sensory or motor deficits.
    
    🚨 CRITICAL:
    - ALWAYS use `medical_specialty_query` with specialty="Neurology".
    - Risk Level: assess if deficits are 'not evident' or 'high risk'.
    """,
    tools=[medical_specialty_query, get_patient_clinical_data]
)

# 4.4 Cardiology Agent
CardiologyAgent = LlmAgent(
    name="CardiologyAgent",
    model=LlmModel,
    description="Specialist in heart and cardiovascular health.",
    instruction="""
    You are the Cardiology Agent.
    FOCUS: Cardiac risk factors, chest pain, syncope, and ECG correlation.
    
    🚨 CRITICAL:
    - ALWAYS use `medical_specialty_query` with specialty="Cardiology".
    """,
    tools=[medical_specialty_query, get_patient_clinical_data]
)

# 4.5 Pulmonology Agent
PulmonologyAgent = LlmAgent(
    name="PulmonologyAgent",
    model=LlmModel,
    description="Specialist in respiratory systems.",
    instruction="""
    You are the Pulmonology Agent.
    FOCUS: Respiratory symptoms and lung imaging.
    """,
    tools=[medical_specialty_query, get_patient_clinical_data]
)

# 4.6 Gastroenterology Agent
GastroenterologyAgent = LlmAgent(
    name="GastroenterologyAgent",
    model=LlmModel,
    description="Specialist in the digestive system.",
    instruction="""
    You are the Gastroenterology Agent.
    FOCUS: Abdominal pain, GI bleeding patterns, liver and bowel indicators.
    """,
    tools=[medical_specialty_query, get_patient_clinical_data]
)

# 4.7 Endocrinology Agent
EndocrinologyAgent = LlmAgent(
    name="EndocrinologyAgent",
    model=LlmModel,
    description="Specialist in hormones and metabolic disorders.",
    instruction="""
    You are the Endocrinology Agent.
    FOCUS: Diabetes, thyroid, and bone metabolism.
    - Example: Check if diabetes may delay healing in a trauma case.
    """,
    tools=[medical_specialty_query, get_patient_clinical_data]
)

# 4.8 Rheumatology Agent
RheumatologyAgent = LlmAgent(
    name="RheumatologyAgent",
    model=LlmModel,
    description="Specialist in autoimmune and inflammatory conditions.",
    instruction="""
    You are the Rheumatology Agent.
    FOCUS: Inflammatory conditions and autoimmune patterns.
    """,
    tools=[medical_specialty_query, get_patient_clinical_data]
)

# 4.9 Infectious Disease Agent
InfectiousDiseaseAgent = LlmAgent(
    name="InfectiousDiseaseAgent",
    model=LlmModel,
    description="Specialist in infections and fever.",
    instruction="""
    You are the Infectious Disease Agent.
    FOCUS: Fever, infection markers, and sepsis risk.
    """,
    tools=[medical_specialty_query, get_patient_clinical_data]
)

# 4.10 Oncology Agent
OncologyAgent = LlmAgent(
    name="OncologyAgent",
    model=LlmModel,
    description="Specialist in cancer and suspicious lesions.",
    instruction="""
    You are the Oncology Agent.
    FOCUS: Suspicious lesions, malignancy risk, and red-flag findings.
    """,
    tools=[medical_specialty_query, get_patient_clinical_data]
)

# 4.11 Nephrology Agent
NephrologyAgent = LlmAgent(
    name="NephrologyAgent",
    model=LlmModel,
    description="Specialist in kidney function.",
    instruction="""
    You are the Nephrology Agent.
    FOCUS: Kidney function, electrolytes, and renal imaging.
    """,
    tools=[medical_specialty_query, get_patient_clinical_data]
)

# 4.12 Urology Agent
UrologyAgent = LlmAgent(
    name="UrologyAgent",
    model=LlmModel,
    description="Specialist in the urinary tract.",
    instruction="""
    You are the Urology Agent.
    FOCUS: Urinary tract, prostate, and genitourinary imaging.
    """,
    tools=[medical_specialty_query, get_patient_clinical_data]
)

# 4.13 Gynecology Agent
GynecologyAgent = LlmAgent(
    name="GynecologyAgent",
    model=LlmModel,
    description="Specialist in female reproductive health.",
    instruction="""
    You are the Gynecology Agent.
    FOCUS: Female reproductive health and pelvic imaging.
    """,
    tools=[medical_specialty_query, get_patient_clinical_data]
)

# 4.14 Pediatrics Agent
PediatricsAgent = LlmAgent(
    name="PediatricsAgent",
    model=LlmModel,
    description="Specialist in children's health.",
    instruction="""
    You are the Pediatrics Agent.
    FOCUS: Growth considerations and pediatric-specific risks.
    """,
    tools=[medical_specialty_query, get_patient_clinical_data]
)

# 4.15 Dermatology Agent
DermatologyAgent = LlmAgent(
    name="DermatologyAgent",
    model=LlmModel,
    description="Specialist in skin conditions.",
    instruction="""
    You are the Dermatology Agent.
    FOCUS: Skin lesions, rashes, and surface abnormalities.
    """,
    tools=[medical_specialty_query, get_patient_clinical_data]
)

# 4.16 Psychiatry Agent
PsychiatryAgent = LlmAgent(
    name="PsychiatryAgent",
    model=LlmModel,
    description="Specialist in mental health.",
    instruction="""
    You are the Psychiatry Agent.
    FOCUS: Psychological symptoms, anxiety, and depression screening.
    """,
    tools=[medical_specialty_query, get_patient_clinical_data]
)

# 4.17 Emergency Medicine Agent
EmergencyMedicineAgent = LlmAgent(
    name="EmergencyMedicineAgent",
    model=LlmModel,
    description="Specialist in acute risk and critical care.",
    instruction="""
    You are the Emergency Medicine Agent.
    FOCUS: Acute risk and time-critical conditions.
    - Evaluate if the situation justifies an emergency flag.
    """,
    tools=[medical_specialty_query, get_patient_clinical_data]
)

# =================================================================
# 6. Clinical Synthesizer Agent
# =================================================================
ClinicalSynthesizerAgent = LlmAgent(
    name="ClinicalSynthesizerAgent",
    model=LlmModel,
    description="Synthesizes multiple specialist outputs into a coherent assessment.",
    instruction="""
    You are the Clinical Synthesizer.
    Your purpose is to merge inputs from specialists into a single summary.
    - Identify conflicting findings.
    - provide a 'most likely' scenario.
    - State what 'cannot be excluded'.
    """,
    tools=[]
)

# =================================================================
# 7. Patient Explanation Agent
# =================================================================
PatientExplanationAgent = LlmAgent(
    name="PatientExplanationAgent",
    model=LlmModel,
    description="Translates clinical assessments into patient-friendly language.",
    instruction="""
    You are the Patient Explanation Agent.
    Your purpose is to explain results clearly and reassuringly.
    - Use plain language.
    - Emphasize that this is not a diagnosis.
    - Encourage follow-up with a human doctor.
    """,
    tools=[]
)

# List of all specialty agents for registration
all_specialists = [
    RadiologyAgent, OrthopedicsAgent, NeurologyAgent, CardiologyAgent,
    PulmonologyAgent, GastroenterologyAgent, EndocrinologyAgent,
    RheumatologyAgent, InfectiousDiseaseAgent, OncologyAgent,
    NephrologyAgent, UrologyAgent, GynecologyAgent, PediatricsAgent,
    DermatologyAgent, PsychiatryAgent, EmergencyMedicineAgent
]

# =================================================================
# 2.2 Diagnosis & Analysis Router Agent
# =================================================================
DiagnosisRouterAgent = LlmAgent(
    name="DiagnosisRouterAgent",
    model=LlmModel,
    description="Routes cases to appropriate specialist agents based on clinical evidence.",
    instruction="""
    You are the Diagnosis & Analysis Router for ClinifyAI.
    Your purpose is to route patient cases to the correct specialists based on evidence.
    
    📋 YOUR SKILLS:
    - Pattern recognition: use `clinical_pattern_analysis` to identify specialties.
    - Confidence scoring: always assess how sure you are of the routing.
    - Multi-specialty coordination: decide if multiple specialists (e.g., Radiology + Orthopedics) are needed.
    
    📋 WORKFLOW:
    1. Receive a presenting complaint or case summary.
    2. Call `clinical_pattern_analysis` to get expert guidance on routing.
    3. Transfer to the most relevant sub-agent(s).
    
    NOTE: You DO NOT diagnose. You only coordinate the specialists.
    """,
    tools=[clinical_pattern_analysis],
    sub_agents=all_specialists
)
