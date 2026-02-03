---
name: clinify-adk
description: Implementation guide for the ClinifyAI agentic system. Defines the architecture for RootAgent coordination, specialized clinical sub-agents, dynamic instruction providers, and structured UI response cards.
---

# ClinifyAI: Clinical Agent Architecture

**Guidelines for maintaining and extending the ClinifyAI agentic ecosystem.**

---

## 🏛️ ARCHITECTURAL PRINCIPLES

1.  **COORDINATED HIERARCHY**:
    - **RootAgent (Dr. Clinify)**: Acts as the primary router and coordinator. It must NEVER perform clinical tasks directly but should delegate to specialized sub-agents based on intent.
    - **Sub-Agents**: Specialized clinicians (e.g., `DoctorAgent`, `PatientInfoAgent`, `CardiologyAgent`) with bounded toolsets and domain-specific protocols.

2.  **DYNAMIC INSTRUCTION PROVIDERS**:
    - Agent instructions should NOT be static strings.
    - Use **Instruction Providers** (functions that take `ReadonlyContext`) to inject real-time data (e.g., Patient Name, Allergies, Medical History) into every turn.
    - Logic for these resides in `clinifyAI/instruction_providers.py`.

3.  **CENTRALIZED CONTEXT MANAGEMENT**:
    - Shared patient state is handled by the `agent_context_manager`.
    - Tools should retrieve/update context via `agent_context_manager.get_context("PatientProfile")` rather than passing state through agent arguments.

4.  **STRUCTURED UI RESPONSES**:
    - Tools should return JSON matching specific React schemas.
    - Every tool response intended for the UI must include a `response_type` (e.g., `physician_final_report`, `patient_onboarding`).
    - Use `ToolResponseHandler` to push these updates via WebSockets with optional LLM cancellation.

---

## 🗂️ PROJECT STRUCTURE (CLINIFY-SPECIFIC)

```text
clinifyAI/
├── root_agent.py           # Dr. Clinify (Router & Orchestrator)
├── instruction_providers.py # Dynamic prompt generators
├── context_manager.py      # Shared state (PatientProfile, etc.)
├── agent_runner.py         # Core execution & error handling logic
├── sub_agents/             # Domain-specific packages
│   ├── doctor/             # General physician logic
│   │   ├── doctor_agent.py
│   │   └── general_physician_tools.py
│   ├── patient_onboarding/ # Intake coordinator
│   │   ├── patient_onboarding_agent.py
│   │   └── patient_onboarding_tools.py
│   └── cardiology/         # Specialist agent (expand as needed)
└── utils/                  # Shared utilities (WebSockets, Task Management)
```

---

## 🛠️ TOOL IMPLEMENTATION PATTERNS

### 1. Data Collection Tool (Intake)
Used to update the patient profile. Must emit a `patient_onboarding` response type.
- **Pattern**: `update_patient_session_context`
- **Rule**: Merge incoming args with existing context to prevent data loss.

### 2. Clinical Assessment Tool (MedGemma)
Used for structured medical reasoning. 
- **Pattern**: `general_physician_assessment`
- **Rule**: Support `is_concluding` flag to switch between inquiry (interim) and technical report (final) schemas.
- **Rule**: Always ground the prompt in the full `PatientProfile` retrieved from context.

### 3. WebSocket Push
Use `ToolResponseHandler` to send data to the frontend immediately.
```python
tool_handler = create_tool_handler("MyAgent")
tool_handler.send_websocket_notification(json_data, cancel_llm_processing=True)
```

---

## 📋 CODING GUIDELINES (BEST PRACTICES)

- 🧪 **Clinical Tone**: Use third-person, professional language. Always refer to "the patient" or the patient's name. Avoid conversational "I/me/my".
- 🏷️ **Action Tags**: Use intent markers like `[ACTION: CONCLUDE_ASSESSMENT]` in user/agent messages to trigger specific tool behaviors.
- 🛑 **Agent Silence**: When a tool renders a complex UI card (like a final report), instruct the LLM to STOP generating text to avoid redundant summaries.
- 🔄 **State Isolation**: Ensure the `tenant_id` and `session_id` are respected in all database and context manager calls.

---

## 🚀 BOOTSTRAPPING NEW FEATURES

1. **New Specialist**:
   - Create directory in `sub_agents/`.
   - Define tools in `specialist_tools.py`.
   - Add a dynamic instruction provider in `instruction_providers.py`.
   - Update `RootAgent` delegation logic to recognize the new specialty.

2. **New UI Template**:
   - Add a new `response_type` on the backend.
   - Implement the corresponding React component in `frontend/src/components/ResponseCards.jsx`.
   - Map the new type in `ChatInterface.jsx`.

---
**Maintained by ClinifyAI Architecture Team**
