"""
Friendly names for ClinifyAI agents.
"""

AGENT_NAMES = {
    # Specialists
    "CardiologyAgent": "Dr. Beat",
    "DermatologyAgent": "Dr. Skin",
    "EndocrinologyAgent": "Dr. Gland",
    "GastroenterologyAgent": "Dr. Gut",
    "GynecologyAgent": "Dr. Bloom",
    "InfectiousDiseaseAgent": "Dr. Guard",
    "NephrologyAgent": "Dr. Renal",
    "NeurologyAgent": "Dr. Neuron",
    "OncologyAgent": "Dr. Hope",
    "OphthalmologyAgent": "Dr. Lens",
    "OrthopedicsAgent": "Dr. Bone",
    "PediatricsAgent": "Dr. Kiddo",
    "PsychiatryAgent": "Dr. Insight",
    "PulmonologyAgent": "Dr. Breath",
    "RadiologyAgent": "Dr. Ray",
    "RheumatologyAgent": "Dr. Joint",
    "UrologyAgent": "Dr. Flow",
    
    # Core Agents
    "DoctorAgent": "Dr. Clinify",
    "GeneralAgent": "Clinify Assistant",
    "PatientAssistantAgent": "Dr. Assist",
    "MediaProcessingAgent": "Dr. Lens",
    "LabAnalystAgent": "Dr. Lens",
    "EmergencyMedicineAgent": "Dr. Quick",
    "GeneralPhysicianAgent": "Dr. Care",
    "RiskTriageAgent": "Dr. Priority",
    
    # Orchestrators
    "RootAgent": "Dr. Clinify",
    "DiagnosisRouterAgent": "Dr. Triage",
    "RouterAgent": "Dr. Triage",
    "SynthesizerAgent": "Dr. Synapse",
    "ClinicalSynthesizerAgent": "Dr. Synapse",
    "PatientExplanationAgent": "Dr. Assist"
}

def get_agent_friendly_name(agent_id: str) -> str:
    """Get a friendly name for an agent ID."""
    if not agent_id:
        return "Dr. Clinify"
    
    # Handle both tool names and agent names
    name = agent_id
    if name.endswith("Agent"):
        pass
    elif "specialty" in name.lower() or "medical" in name.lower():
        # Map tool to specialist if we can detect it
        pass
        
    return AGENT_NAMES.get(name, name)
