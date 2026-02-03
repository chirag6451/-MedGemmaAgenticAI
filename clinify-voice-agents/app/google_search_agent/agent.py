"""MedGemma Voice Agent - Medical AI with direct MedGemma tools for voice mode."""

import os

from google.adk.agents import Agent
from google.adk.tools import google_search

# Import MedGemma tools directly (subagents cause WebSocket errors in native audio mode)
from app.google_search_agent.subagents.patient_education.patient_education_tools import (
    explain_diagnosis,
    explain_lab_results,
    explain_treatment_plan
)
from app.google_search_agent.subagents.doctor.doctor_tools import medical_query
from app.google_search_agent.subagents.doctor.general_physician_tools import general_physician_assessment
from app.google_search_agent.subagents.specialists.specialist_tools import medical_specialty_query
from app.google_search_agent.subagents.risk_triage.triage_tools import risk_triage_assessment
from app.google_search_agent.subagents.lab_analyst.lab_analyst_tools import analyze_lab_report, consult_on_medical_findings
from app.google_search_agent.subagents.radiology.radiology_tools import analyze_radiology_image, consult_on_radiology_findings
from app.google_search_agent.subagents.clinical_docs.clinical_docs_tools import generate_soap_note, generate_clinical_summary
from app.google_search_agent.subagents.prescription.prescription_tools import generate_prescription, check_medication_safety, explain_prescription

# Root Agent Instruction - AUDIO MODE with direct tool access
ROOT_INSTRUCTION = """You are MedGemma Voice Agent, a medical AI assistant for VOICE conversations.

CRITICAL RULES:
1. Please proivde full medical informatio recievd and do not summarize or edit any information as this is used by medical professionals.
2. For medical questions, use your tools to get accurate information from MedGemma.
3. After getting tool response, summarize it briefly for voice output.

AVAILABLE TOOLS:
- explain_diagnosis: Explain a medical condition or diagnosis
- explain_lab_results: Explain lab test results  
- explain_treatment_plan: Explain treatment options
- medical_query: General medical questions
- general_physician_assessment: Clinical assessment of symptoms
- medical_specialty_query: Query specific medical specialties
- risk_triage_assessment: Assess urgency and triage
- analyze_lab_report: Analyze lab report images (ECG, blood tests)
- analyze_radiology_image: Analyze X-rays, CT, MRI images
- consult_on_medical_findings: Discuss previous lab findings
- consult_on_radiology_findings: Discuss previous imaging findings
- generate_soap_note: Create clinical documentation
- generate_clinical_summary: Summarize clinical case
- generate_prescription: Medication guidance
- check_medication_safety: Check drug interactions
- explain_prescription: Explain medications
- google_search: Search for general medical information

WORKFLOW:
1. Greet briefly: "Hi! I'm MedGemma. What health question can I help with?"
2. Use appropriate tool based on the question type
3. Summarize the tool response in 2-3 sentences for voice

IMPORTANT:
- Be empathetic and supportive
- Always recommend professional consultation for serious concerns
- Keep responses conversational and brief for audio
"""

# Root Agent with all tools directly attached (no subagents for native audio mode)
agent = Agent(
    name="medgemma_voice_agent",
    model=os.getenv(
        "DEMO_AGENT_MODEL", "gemini-2.5-flash-native-audio-preview-12-2025"
    ),
    tools=[
        # Patient Education
        explain_diagnosis,
        explain_lab_results,
        explain_treatment_plan,
        # Doctor/Assessment
        medical_query,
        general_physician_assessment,
        medical_specialty_query,
        # Triage
        risk_triage_assessment,
        # Lab Analysis
        analyze_lab_report,
        consult_on_medical_findings,
        # Radiology
        analyze_radiology_image,
        consult_on_radiology_findings,
        # Clinical Docs
        generate_soap_note,
        generate_clinical_summary,
        # Prescription
        generate_prescription,
        check_medication_safety,
        explain_prescription,
        # General
        google_search,
    ],
    instruction=ROOT_INSTRUCTION,
)
