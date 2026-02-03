import { useState } from 'react'
import ChatInterface from './components/ChatInterface'
import './App.css'

const highlights = [
  {
    title: 'Multimodal imaging intelligence',
    description:
      'MedGemma 1.5 4B adapts to CT, MRI, WSI, longitudinal imaging, and anatomical localization for report generation and visual Q&A.',
  },
  {
    title: 'Clinical text reasoning',
    description:
      'MedGemma 27B delivers strong medical comprehension for triage, clinical decision support, and summarization with validation before deployment.',
  },
  {
    title: 'Structured data extraction',
    description:
      'MedGemma 1.5 4B improves medical document parsing, lab report structuring, and EHR interpretation for workflow automation.',
  },
]

const useCases = [
  {
    name: 'Medical image interpretation',
    details:
      'Generate structured radiology-style narratives, detect anomalies, and answer contextual questions about imaging studies.',
  },
  {
    name: 'Medical text comprehension',
    details:
      'Support patient interviewing, clinical reasoning, and summarization for care coordination and documentation.',
  },
  {
    name: 'Voice dictation workflows',
    details:
      'MedASR (Conformer-based) enables medical speech-to-text for dictation, transcription, and ambient clinical notes.',
  },
]

const agentSpecialties = [
  'Cardiology',
  'Dermatology',
  'General Practice',
  'Radiology',
  'Neurology',
  'Pediatrics',
]

function App() {
  const [showChat, setShowChat] = useState(false)

  if (showChat) {
    return (
      <div className="app app-chat">
        <header className="nav nav--chat">
          <div className="brand">
            <span className="brand__mark">MG</span>
            <div>
              <p className="brand__title">MedGemma Agentic AI</p>
              <p className="brand__meta">MedGemma Live Console</p>
            </div>
          </div>
          <div className="nav__actions">
            <span className="nav__tag">Secure session</span>
            <button className="button button--ghost" onClick={() => setShowChat(false)}>
              Back to landing
            </button>
          </div>
        </header>
        <div className="chat-shell">
          <div className="chat-shell__top">
            <div>
              <p className="eyebrow">Live workspace</p>
            </div>
            <div className="chat-shell__meta">
              <span>MedGemma 1.5 4B + 27B</span>
              <span>MedASR ready</span>
            </div>
          </div>
          <ChatInterface />
        </div>
        <footer className="footer footer--chat footer--tiny">
          <span>Developed by Chirag Kansara</span>
        </footer>
      </div>
    )
  }

  return (
    <div className="app">
      <div className="background-orb orb-one" />
      <div className="background-orb orb-two" />
      <header className="nav">
        <div className="brand">
          <span className="brand__mark">MG</span>
          <div>
            <p className="brand__title">MedGemma Agentic AI</p>
            <p className="brand__meta">MedGemma Marketing</p>
          </div>
        </div>
        <div className="nav__actions">
          <a className="nav__link" href="#use-cases">Use cases</a>
          <a className="nav__link" href="#platform">Platform</a>
          <a className="nav__link" href="#agents">Agents</a>
          <button className="button" onClick={() => setShowChat(true)}>
            Open Chat UI
          </button>
        </div>
      </header>

      <main className="hero">
        <div className="hero__content">
          <p className="eyebrow">Health AI Developer Foundations (HAI-DEF)</p>
          <h1>Agentic clinical intelligence for everyday medical workflows.</h1>
          <p className="lead">
            MedGemma combines the MedGemma model family with Google ADK orchestration to deliver a multi-agent medical
            experience tailored to specialties and common care scenarios.
          </p>
          <div className="hero__actions">
            <button className="button button--primary" onClick={() => setShowChat(true)}>
              Text Agent
            </button>
            <button className="button button--ghost" onClick={() => window.open('http://0.0.0.0:8031/', '_blank')}>
              Voice Agent
            </button>
          </div>
          <div className="hero__metrics">
            <div>
              <p className="metric">4B & 27B</p>
              <p className="metric__label">MedGemma model sizes</p>
            </div>
            <div>
              <p className="metric">Multimodal</p>
              <p className="metric__label">Images + text + voice</p>
            </div>
            <div>
              <p className="metric">Agentic UI</p>
              <p className="metric__label">Specialists by role</p>
            </div>
          </div>
        </div>
        <div className="hero__panel">
          <div className="panel">
            <div className="panel__header">
              <p>Live protocol summary</p>
              <span>Now</span>
            </div>
            <div className="panel__body">
              <p className="panel__title">Multi-agent care routing</p>
              <p>
                Assign cardiology, dermatology, and general practice agents to the same patient thread while MedGemma
                handles imaging + clinical reasoning.
              </p>
              <div className="panel__tags">
                <span>CT + MRI ready</span>
                <span>EHR parsing</span>
                <span>MedASR dictation</span>
              </div>
            </div>
            <div className="panel__footer">
              <button className="button button--ghost" onClick={() => setShowChat(true)}>
                Open Chat UI
              </button>
              <p className="panel__note">Not clinical grade. Validate before production use.</p>
            </div>
          </div>
        </div>
      </main>

      <section className="section" id="use-cases">
        <div className="section__title">
          <h2>Core MedGemma capabilities</h2>
          <p>Target common medical use cases while respecting HAI-DEF terms of use.</p>
        </div>
        <div className="grid">
          {useCases.map((useCase) => (
            <article key={useCase.name} className="card">
              <h3>{useCase.name}</h3>
              <p>{useCase.details}</p>
            </article>
          ))}
        </div>
      </section>

      <section className="section section--alt" id="platform">
        <div className="section__title">
          <h2>Why MedGemma</h2>
          <p>Built for developer teams building safe, adaptive medical AI workflows.</p>
        </div>
        <div className="grid grid--highlight">
          {highlights.map((item) => (
            <article key={item.title} className="card card--accent">
              <h3>{item.title}</h3>
              <p>{item.description}</p>
            </article>
          ))}
        </div>
      </section>

      <section className="section" id="agents">
        <div className="section__title">
          <h2>Specialist agents available now</h2>
          <p>MedGemma provides a role-aware UI with specialized agents coordinated by Google ADK.</p>
        </div>
        <div className="agent-grid">
          {agentSpecialties.map((agent) => (
            <div key={agent} className="agent-chip">
              <span>{agent}</span>
            </div>
          ))}
        </div>
        <div className="section__footer">
          <button className="button button--primary" onClick={() => setShowChat(true)}>
            Talk to an agent
          </button>
          <p className="subtext">Add new specialties by extending the agent registry in `clinifyAI/sub_agents`.</p>
        </div>
      </section>

      <footer className="footer">
        <div>
          <p className="brand__title">MedGemma</p>
          <p className="footer__text">Agentic medical workflows powered by MedGemma and MedASR.</p>
        </div>
        <div className="footer__meta">
          <p>Open Chat UI for the live experience.</p>
          <button className="button button--ghost" onClick={() => setShowChat(true)}>
            Launch Chat
          </button>
        </div>
      </footer>
    </div>
  )
}

export default App
