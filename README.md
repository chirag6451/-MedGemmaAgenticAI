# MedGemma Agentic AI

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Health AI Developer Foundations](https://img.shields.io/badge/HAI--DEF-Compliant-blue.svg)](https://developers.google.com/health-ai-developer-foundations)

> **Agentic clinical intelligence for everyday medical workflows.**

MedGemma combines the **MedGemma model family** with **Google ADK orchestration** to deliver a multi-agent medical experience tailored to specialties and common care scenarios.

| Text Agent | Voice Agent | 4B & 27B | Multimodal | Agentic UI |
|:----------:|:-----------:|:--------:|:----------:|:----------:|
| ✅ | ✅ | MedGemma model sizes | Images + text + voice | Specialists by role |

> ⚠️ **Not clinical grade. Validate before production use.**

---

## 🔬 About MedGemma

The **MedGemma collection** contains Google's most capable open models for medical text and image comprehension, built on **Gemma 3**. Developers can use MedGemma to accelerate building healthcare-based AI applications.

### Available Versions

| Version | Parameters | Capabilities |
|---------|------------|--------------|
| **MedGemma 1.5** | 4B | Multimodal (text + images) |
| **MedGemma 1** | 4B | Multimodal (text + images) |
| **MedGemma 1** | 27B | Text-only and multimodal versions |

For details about model usage and training, see the [MedGemma Model Card](https://huggingface.co/google/medgemma-7b).

---

## 🎤 About MedASR

**MedASR** is a speech-to-text model based on the **Conformer architecture** that is pre-trained for medical dictation and transcription. Developers can use MedASR as a foundational model to build efficient healthcare-based voice applications.

### Model Specifications

| Specification | Details |
|---------------|---------|
| **Architecture** | Conformer-based |
| **Parameters** | 105 million |
| **Audio Input** | Mono-channel, 16kHz, int16 waveform |
| **Output** | Text-only transcriptions |
| **Training Data** | ~5,000 hours of de-identified physician dictations |
| **Specialties** | Radiology, Internal Medicine, Family Medicine |

---

## 🏢 About Google ADK

**Google Agent Development Kit (ADK)** provides the orchestration framework for building multi-agent AI systems. It enables:

- **Agent routing** and intent classification
- **Tool integration** for external services
- **Session management** for stateful conversations
- **Streaming support** for real-time voice interactions

Learn more: [Google ADK Documentation](https://google.github.io/adk-docs/)

---

## 🎯 Multi-Agent Care Routing

Assign **cardiology**, **dermatology**, and **general practice** agents to the same patient thread while MedGemma handles imaging + clinical reasoning.

- **CT + MRI ready**
- **EHR parsing**
- **MedASR dictation**

---

## 🧠 Core MedGemma Capabilities

Target common medical use cases while respecting HAI-DEF terms of use.

### Medical Image Interpretation
Generate structured radiology-style narratives, detect anomalies, and answer contextual questions about imaging studies.

### Medical Text Comprehension
Support patient interviewing, clinical reasoning, and summarization for care coordination and documentation.

### Voice Dictation Workflows
MedASR (Conformer-based) enables medical speech-to-text for dictation, transcription, and ambient clinical notes.

---

## 💡 Why MedGemma

Built for developer teams building safe, adaptive medical AI workflows.

| Capability | Description |
|------------|-------------|
| **Multimodal Imaging Intelligence** | MedGemma 1.5 4B adapts to CT, MRI, WSI, longitudinal imaging, and anatomical localization for report generation and visual Q&A. |
| **Clinical Text Reasoning** | MedGemma 27B delivers strong medical comprehension for triage, clinical decision support, and summarization with validation before deployment. |
| **Structured Data Extraction** | MedGemma 1.5 4B improves medical document parsing, lab report structuring, and EHR interpretation for workflow automation. |

---

## 🩺 Specialist Agents

MedGemma provides a role-aware UI with specialized agents coordinated by Google ADK.

| Cardiology | Dermatology | General Practice | Radiology | Neurology | Pediatrics |
|:----------:|:-----------:|:----------------:|:---------:|:---------:|:----------:|
| ❤️ | 🩹 | 🏥 | 📷 | 🧠 | 👶 |

### Text Agent Sub-Agents

| Agent | Purpose |
|-------|---------|
| `DoctorAgent` | General assessment and diagnosis |
| `RadiologyAgent` | Medical imaging analysis and interpretation |
| `PrescriptionAgent` | Medication safety and drafting |
| `ClinicalDocsAgent` | SOAP notes and clinical summaries |

### Voice Agent Sub-Agents

| Agent | Purpose |
|-------|---------|
| `PatientInfoAgent` | Patient onboarding and data collection |
| `TriageAgent` | Symptom assessment and urgency classification |
| `DoctorAgent` | Medical consultation and recommendations |
| `LabAnalystAgent` | Lab results interpretation |
| `PatientEducationAgent` | Health education and guidance |

> Add new specialties by extending the agent registry in `clinify-agents/clinifyAI/sub_agents` or `clinify-voice-agents/app/google_search_agent/subagents`.

---

## 📁 Project Structure

```
MedGemmaAgents/
├── clinify-agents/              # Text-based agentic platform
│   ├── clinifyAI/               # Core agent logic
│   │   ├── api/                 # FastAPI backend
│   │   ├── sub_agents/          # Specialist agents
│   │   └── tools/               # Agent tools
│   └── frontend/                # React frontend
│
├── clinify-voice-agents/        # Voice-based agentic platform
│   ├── app/
│   │   ├── main.py              # FastAPI application
│   │   ├── google_search_agent/ # Agent definitions
│   │   │   ├── agent.py         # Main orchestrator
│   │   │   ├── subagents/       # Voice specialist agents
│   │   │   └── context_manager.py
│   │   └── static/              # Web UI
│   └── tests/
│
└── README.md                    # This file
```

---

## 🚀 Getting Started

### Prerequisites

- Python 3.10+
- Node.js 18+ (for text agent frontend)
- Google API Key for Gemini / MedGemma
- [uv](https://docs.astral.sh/uv/) (recommended for voice agents)

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `GOOGLE_API_KEY` | Gemini / MedGemma API key | ✅ |
| `MEDGEMMA_URL` | MedGemma model server URL | Text Agent |
| `MEDASR_URL` | MedASR server URL | Text Agent |
| `GOOGLE_GENAI_USE_VERTEXAI` | Use Vertex AI instead of Gemini | Voice Agent |
| `DEMO_AGENT_MODEL` | Model for voice agent | Voice Agent |

---

## 💬 Text Agent Setup

```bash
cd clinify-agents

# Setup backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Setup frontend
cd frontend && npm install && cd ..

# Configure
cp .env.example .env
# Edit .env with your keys

# Run backend (port 3333)
export PYTHONPATH=$PYTHONPATH:$(pwd)
python3 -m clinifyAI.api.app

# Run frontend (port 5173) - in another terminal
cd frontend && npm run dev
```

**Access**: http://localhost:5173

---

## 🎙️ Voice Agent Setup

```bash
cd clinify-voice-agents

# Install dependencies
uv sync
# Or: python3 -m venv .venv && source .venv/bin/activate && pip install -e .

# Configure
cp .env.example .env
# Edit .env with your GOOGLE_API_KEY

# Run server (port 8000)
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000
```

**Access**: http://localhost:8000

### Voice Interaction

1. Click on any agent card to start
2. Click "Start Voice" to enable microphone
3. Speak naturally to the agent
4. Receive audio responses with real-time transcription

### Supported Models (Voice)

- `gemini-2.5-flash-preview-native-audio-dialog`
- `gemini-2.5-flash-exp-native-audio-thinking-dialog`

---

## 🏗 Architecture

### Text Agent Architecture

```
┌─────────────┐     ┌──────────────┐     ┌─────────────┐
│  React UI   │────▶│  FastAPI     │────▶│  MedGemma   │
│  (Vite)     │◀────│  + ADK       │◀────│  Models     │
└─────────────┘     └──────────────┘     └─────────────┘
```

### Voice Agent Architecture

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────┐
│  Voice Client   │────▶│  FastAPI Server  │────▶│  Gemini Live    │
│  (Browser)      │◀────│  + ADK Runner    │◀────│  API            │
└─────────────────┘     └──────────────────┘     └─────────────────┘
```

Both follow a **hub-and-spoke** pattern:
- **RootAgent**: Routes user intent to specialized sub-agents
- **Sub-Agents**: Domain-specific medical expertise
- **Google ADK**: Orchestration and tool framework

---

## 🛠 Development

### Code Formatting (Voice Agent)

```bash
uv run ruff check .
uv run ruff format .
```

### Running Tests

```bash
# Voice agent
cd clinify-voice-agents && uv run pytest

# Text agent
cd clinify-agents && pytest
```

---

## 🛠 Troubleshooting

- **ModuleNotFoundError**: Ensure `PYTHONPATH` is set correctly
- **WebSocket Disconnection**: Verify backend URL in `.env`
- **Audio Issues**: Check microphone permissions in browser

---

## ⚖️ Health AI Developer Foundations (HAI-DEF) Terms of Use

This project uses models from **Health AI Developer Foundations (HAI-DEF)** by Google. By using this software, you agree to the [HAI-DEF Terms of Use](https://developers.google.com/health-ai-developer-foundations/terms).

### Key Definitions

| Term | Definition |
|------|------------|
| **Clinical Use** | Any use in diagnosis or treatment of patients (including research studies) |
| **HAI-DEF** | Machine learning models, trained weights, and parameters from Google's Health AI Developer Foundations |
| **Model Derivatives** | Modifications, works based on HAI-DEF, or models created via transfer learning/distillation |
| **Output** | Information content generated by HAI-DEF or Model Derivatives |

### Usage Requirements

✅ **Permitted Uses:**
- Research and development
- Building healthcare AI applications
- Creating Model Derivatives (with proper attribution)
- Distribution with proper notices and terms

❌ **Prohibited Uses:**
- Uses described in the [HAI-DEF Prohibited Use Policy](https://developers.google.com/health-ai-developer-foundations/prohibited-use-policy)
- Uses that would make Google a "manufacturer" of a medical device
- Violations of applicable laws and regulations

### Distribution Requirements

When distributing HAI-DEF or Model Derivatives, you must:

1. Include use restrictions as enforceable provisions
2. Provide recipients a copy of the HAI-DEF Terms of Use
3. Seek Health Regulatory Authorization when applicable
4. Include prominent notices for modified files
5. Include the following notice:

> "HAI-DEF is provided under and subject to the Health AI Developer Foundations Terms of Use found at https://developers.google.com/health-ai-developer-foundations/terms"

### Important Disclaimers

> ⚠️ **WARRANTY DISCLAIMER**: HAI-DEF Services and Outputs are provided "AS IS" without warranties of any kind. You are solely responsible for determining appropriateness of use and assume all risks.

> ⚠️ **NOT MEDICAL ADVICE**: Google is not furnishing medical advice or healthcare services by providing HAI-DEF.

> ⚠️ **LIABILITY LIMITATION**: Google and affiliates are not liable for any damages arising from use of HAI-DEF Services.

### Indemnification

You agree to defend and indemnify Google against liabilities arising from:
- Violation of HAI-DEF Terms
- Damage resulting from your use of HAI-DEF
- Gross negligence or willful misconduct
- IP infringement claims related to your modifications

### Termination

Google may terminate the agreement if:
- You breach any term
- A Health Regulatory Authority may deem Google a "manufacturer"

Upon termination, you must delete all copies of HAI-DEF and Model Derivatives.

**Full Terms**: [https://developers.google.com/health-ai-developer-foundations/terms](https://developers.google.com/health-ai-developer-foundations/terms)

---

## 📜 License

MIT License - see [LICENSE](LICENSE) file for details.

**Note**: While this project's code is MIT licensed, the underlying MedGemma and MedASR models are subject to the HAI-DEF Terms of Use. Recipe source code, model inference code, and utility code from HAI-DEF are licensed under [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0).

## 👨‍💻 Author

**Chirag Kansara**  
📧 chirag@indapoint.com

## 🙏 Acknowledgments

- Built with [Google ADK](https://google.github.io/adk-docs/)
- Powered by [MedGemma](https://huggingface.co/google/medgemma-7b) & [Gemini](https://ai.google.dev/)
- Subject to [HAI-DEF Terms of Use](https://developers.google.com/health-ai-developer-foundations/terms)
- UI: [React](https://react.dev/) + [Bootstrap 5](https://getbootstrap.com/)

---

> **MedGemma** — Agentic medical workflows powered by MedGemma and MedASR.
