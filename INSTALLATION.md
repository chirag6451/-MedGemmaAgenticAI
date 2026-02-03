# Installation Guide

Complete installation instructions for **MedGemma Agentic AI** - Text and Voice agents.

---

## Prerequisites

### System Requirements

| Requirement | Text Agent | Voice Agent |
|-------------|------------|-------------|
| **Python** | 3.9+ | 3.10+ |
| **Node.js** | 18+ | Not required |
| **npm** | 9+ | Not required |

### API Keys Required

| Key | Purpose | Get it from |
|-----|---------|-------------|
| `GOOGLE_API_KEY` | Gemini / MedGemma API | [Google AI Studio](https://aistudio.google.com/apikey) |
| `OPENAI_API_KEY` | Optional - OpenAI models | [OpenAI Platform](https://platform.openai.com/api-keys) |
| `OPENROUTER_API_KEY` | Optional - OpenRouter | [OpenRouter](https://openrouter.ai/keys) |

### Optional Services

- **MedGemma Server** - For local MedGemma model inference
- **MedASR Server** - For medical speech-to-text
- **Redis** - For distributed session management

---

## Quick Start

### Clone the Repository

```bash
git clone https://github.com/your-username/MedGemmaAgents.git
cd MedGemmaAgents
```

---

## Text Agent Installation

The text agent provides a web-based chat interface for medical consultations.

### 1. Navigate to Text Agent Directory

```bash
cd clinify-agents
```

### 2. Create Python Virtual Environment

```bash
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

### 3. Install Python Dependencies

```bash
pip install -r requirements.txt
```

**Dependencies installed:**
- `google-generativeai` - Google Gemini API
- `google-adk` - Google Agent Development Kit
- `fastapi` - Web framework
- `uvicorn` - ASGI server
- `sqlalchemy` - Database ORM
- `httpx` - HTTP client
- `python-dotenv` - Environment management
- `pydantic` - Data validation

### 4. Install Frontend Dependencies

```bash
cd frontend
npm install
cd ..
```

**Frontend stack:**
- React 19
- Vite 7
- Lucide React (icons)
- PDF.js (document viewing)

### 5. Configure Environment

```bash
cp .env.example .env
```

Edit `.env` with your configuration:

```bash
# Required
GOOGLE_API_KEY=your_google_api_key_here

# Backend URLs
MEDGEMMA_URL=http://localhost:8000
MEDASR_URL=http://localhost:8001
BACKEND_URL=http://localhost:3333

# Optional
OPENAI_API_KEY=your_openai_api_key_here
OPENROUTER_API_KEY=your_openrouter_api_key_here
```

### 6. Run the Text Agent

**Terminal 1 - Backend:**
```bash
export PYTHONPATH=$PYTHONPATH:$(pwd)
python3 -m clinifyAI.api.app
```
Backend runs on: `http://localhost:3333`

**Terminal 2 - Frontend:**
```bash
cd frontend
npm run dev
```
Frontend runs on: `http://localhost:5173`

### 7. Access the Application

Open your browser and navigate to: **http://localhost:5173**

---

## Voice Agent Installation

The voice agent provides real-time bidirectional voice interaction for medical workflows.

### 1. Navigate to Voice Agent Directory

```bash
cd clinify-voice-agents
```

### 2. Install Dependencies

**Option A: Using uv (Recommended)**
```bash
# Install uv if not already installed
curl -LsSf https://astral.sh/uv/install.sh | sh

# Sync dependencies
uv sync
```

**Option B: Using pip**
```bash
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -e .
```

**Dependencies installed:**
- `google-adk>=1.20.0` - Google Agent Development Kit
- `fastapi>=0.115.0` - Web framework
- `uvicorn[standard]>=0.32.0` - ASGI server with WebSocket support
- `python-dotenv>=1.0.0` - Environment management

### 3. Configure Environment

```bash
cp .env.example .env
```

Edit `.env` with your configuration:

```bash
# Required
GOOGLE_API_KEY=your_api_key_here

# API Platform (FALSE for Gemini API, TRUE for Vertex AI)
GOOGLE_GENAI_USE_VERTEXAI=FALSE

# Model Selection
DEMO_AGENT_MODEL=gemini-2.5-flash-preview-native-audio-dialog

# For Vertex AI (if GOOGLE_GENAI_USE_VERTEXAI=TRUE)
# GOOGLE_CLOUD_PROJECT=your_project_id
# GOOGLE_CLOUD_LOCATION=us-central1
```

### 4. Run the Voice Agent

**Using uv:**
```bash
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000
```

**Using pip/venv:**
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### 5. Access the Application

Open your browser and navigate to: **http://localhost:8000**

### 6. Using Voice Interaction

1. Click on any agent card (Patient Onboarding, Triage, etc.)
2. Click **"Start Voice"** to enable microphone
3. Speak naturally to the agent
4. Receive audio responses with real-time transcription
5. Click **"Stop Voice"** to end the session

---

## Running Both Agents

To run both text and voice agents simultaneously:

| Agent | Port | URL |
|-------|------|-----|
| Text Agent Backend | 3333 | http://localhost:3333 |
| Text Agent Frontend | 5173 | http://localhost:5173 |
| Voice Agent | 8000 | http://localhost:8000 |

### Start All Services

**Terminal 1 - Text Agent Backend:**
```bash
cd clinify-agents
source .venv/bin/activate
export PYTHONPATH=$PYTHONPATH:$(pwd)
python3 -m clinifyAI.api.app
```

**Terminal 2 - Text Agent Frontend:**
```bash
cd clinify-agents/frontend
npm run dev
```

**Terminal 3 - Voice Agent:**
```bash
cd clinify-voice-agents
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000
```

---

## Environment Variables Reference

### Text Agent (`clinify-agents/.env`)

| Variable | Description | Default |
|----------|-------------|---------|
| `GOOGLE_API_KEY` | Google Gemini API key | Required |
| `OPENAI_API_KEY` | OpenAI API key | Optional |
| `OPENROUTER_API_KEY` | OpenRouter API key | Optional |
| `MEDGEMMA_URL` | MedGemma server URL | `http://localhost:8000` |
| `MEDASR_URL` | MedASR server URL | `http://localhost:8001` |
| `BACKEND_URL` | Backend API URL | `http://localhost:3333` |
| `MEDGEMMA_TIMEOUT` | Request timeout (seconds) | `60` |
| `MAX_SESSIONS_PER_USER` | Session limit per user | `5` |
| `MAX_MESSAGES_PER_SESSION` | Message limit per session | `50` |
| `USE_REDIS_SESSIONS` | Enable Redis sessions | `false` |
| `REDIS_URL` | Redis connection URL | `redis://localhost:6379/0` |
| `AGENT_TIMEOUT_SECONDS` | Agent response timeout | `30` |
| `RATE_LIMIT_PER_MINUTE` | API rate limit | `60` |

### Voice Agent (`clinify-voice-agents/.env`)

| Variable | Description | Default |
|----------|-------------|---------|
| `GOOGLE_API_KEY` | Google Gemini API key | Required |
| `GOOGLE_GENAI_USE_VERTEXAI` | Use Vertex AI | `FALSE` |
| `DEMO_AGENT_MODEL` | Voice model | `gemini-2.5-flash-preview-native-audio-dialog` |
| `GOOGLE_CLOUD_PROJECT` | GCP project (Vertex AI) | Optional |
| `GOOGLE_CLOUD_LOCATION` | GCP region (Vertex AI) | `us-central1` |
| `HOST` | Server host | `0.0.0.0` |
| `PORT` | Server port | `8000` |
| `DEBUG` | Debug mode | `false` |

---

## Supported Models

### Voice Agent Models (Native Audio)

| Model | Description |
|-------|-------------|
| `gemini-2.5-flash-preview-native-audio-dialog` | Recommended for voice |
| `gemini-2.5-flash-exp-native-audio-thinking-dialog` | With thinking capability |

### Text Agent Models

- Google Gemini models via `google-generativeai`
- MedGemma models via custom server
- OpenAI models (optional)
- OpenRouter models (optional)

---

## Troubleshooting

### Common Issues

**ModuleNotFoundError**
```bash
# Ensure PYTHONPATH is set
export PYTHONPATH=$PYTHONPATH:$(pwd)
```

**WebSocket Disconnection**
- Verify `BACKEND_URL` in `.env` matches your server
- Check firewall settings for WebSocket ports

**Audio Not Working**
- Grant microphone permissions in browser
- Use HTTPS in production (required for microphone access)
- Check browser console for errors

**API Key Errors**
- Verify API key is correct and has required permissions
- Check API quota limits
- Ensure billing is enabled for Google Cloud

**Port Already in Use**
```bash
# Find process using port
lsof -i :3333  # or :5173, :8000

# Kill process
kill -9 <PID>
```

### Development Tools

**Voice Agent - Code Formatting:**
```bash
cd clinify-voice-agents
uv run ruff check .
uv run ruff format .
```

**Running Tests:**
```bash
# Voice agent
cd clinify-voice-agents && uv run pytest

# Text agent
cd clinify-agents && pytest
```

---

## Production Deployment

### Security Checklist

- [ ] Never commit `.env` files
- [ ] Use environment variables in production
- [ ] Enable HTTPS for voice agent (microphone requires secure context)
- [ ] Set appropriate rate limits
- [ ] Review HAI-DEF Terms of Use for compliance

### Docker (Coming Soon)

Docker support for containerized deployment is planned for future releases.

---

## Support

**Author:** Chirag Kansara  
**Email:** chirag@indapoint.com

For issues and feature requests, please open an issue on GitHub.

---

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.

MedGemma and MedASR models are subject to the [HAI-DEF Terms of Use](https://developers.google.com/health-ai-developer-foundations/terms).
