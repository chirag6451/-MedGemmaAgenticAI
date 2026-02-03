# ClinifyAI: Clinical Agent Architecture & Implementation Guide

**This is the definitive technical blueprint for the ClinifyAI agentic system.** Use this guide to understand, maintain, and extend the current architecture.

---

## 🏛️ CORE ARCHITECTURE

ClinifyAI is built on a hierarchical agent model using the Google ADK. The system ensures that clinical context is preserved across specialized agents while maintaining a technical, professional persona.

### 1. The Coordination Layer
- **RootAgent (`clinifyAI/root_agent.py`)**: The orchestrator. It identifies the user's intent and delegates tasks to specialized sub-agents. It must not perform clinical work directly.
- **AgentRunner (`clinifyAI/agent_runner.py`)**: Handles the execution cycle, retry logic (exponential backoff), and sanitizes technical errors into user-friendly clinical messages.

### 2. Specialized Sub-Agents
Located in `clinifyAI/sub_agents/`, each agent is a self-contained unit:
- **`PatientInfoAgent`**: Handles metadata collection, onboarding, and medical history.
- **`DoctorAgent`**: Performs clinical reasoning, symptom analysis, and diagnosis via MedGemma.
- **`CardiologyAgent`**: Example of a domain-specific specialist.

### 3. Dynamic Instruction Providers
Located in `clinifyAI/instruction_providers.py`.
- **Logic**: Instead of static text, agents use functions that generate prompts based on `ReadonlyContext`.
- **Context Injection**: These providers automatically inject the patient's name, age, chronic conditions, and chief complaint into every LLM request.

---

## 🛠️ TOOL & TEMPLATE STRUCTURE

### Tool Implementation
Tools are located within the sub-agent directories (e.g., `doctor/general_physician_tools.py`).
- **Context Manager**: Tools use `clinifyAI.context_manager.agent_context_manager` to read and write persistent clinical state (e.g., `PatientProfile`).
- **Response Schemas**: Tools MUST return JSON or structured data. For UI rendering, they must include a `response_type`.

### Structured UI Templates (Frontend)
Located in `frontend/src/components/ResponseCards.jsx`.
- The system uses **Response Cards** to display complex medical data (SOAP notes, technical reports, enrollment forms).
- **Mapping**: The `ChatInterface.jsx` maps backend `response_type` to specific React components:
  - `physician_final_report` → `PhysicianFinalReportCard`
  - `patient_onboarding` → `PatientOnboardingCard`
  - `general_physician` → `GeneralPhysicianCard`

---

## 📋 OPERATIONAL PROTOCOLS

### Clinical Persona
- **Third-Person Only**: Agents must never use first-person language ("I", "me", "my"). Use "The doctor recommends..." or "The profile shows...".
- **Technical Grounding**: All clinical summaries must be technically rigorous and address the patient by name (or use "the patient" as a fallback).

### Final Report Workflow
- **Action Tags**: The intent `[ACTION: CONCLUDE_ASSESSMENT]` triggers the final तकनीकी report schema.
- **Agent Silence**: When a technical report is generated, the agent is instructed to STOP generating text to ensure the structured card is the primary focus.

---

## 🚀 EXTENDING THE SYSTEM

### To Add a New Specialist:
1. Create a new package in `clinifyAI/sub_agents/`.
2. Add a dynamic prompt provider in `clinifyAI/instruction_providers.py`.
3. Update `RootAgent`'s delegation protocol to route specific medical intents to the new agent.
4. Implement diagnostic or specialty tools in the sub-agent's package.

### To Add a New UI Component:
1. Define a new `response_type` in the backend tool.
2. Create the component in `frontend/src/components/ResponseCards.jsx`.
3. Register the type in `ChatInterface.jsx`'s rendering logic.

---
**Root Workspace**: `/Users/chiraghome/dev/clinify-agents/`
**Maintained by**: ClinifyAI Advanced Engineering Team
