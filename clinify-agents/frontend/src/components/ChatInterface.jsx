
import React, { useState, useEffect, useRef } from 'react';
import { flushSync } from 'react-dom';
import { Send, User, Bot, Loader2, Image as ImageIcon, X, Mic, MicOff } from 'lucide-react';
import * as pdfjsLib from 'pdfjs-dist';
import pdfjsWorker from 'pdfjs-dist/build/pdf.worker.min.mjs?url';

// Set PDF.js worker using Vite's ?url import
pdfjsLib.GlobalWorkerOptions.workerSrc = pdfjsWorker;
import { AssessmentCard, DiagnosisCard, MediaCard, LabReportCard, RadiologyCard, TriageCard, TriageFinalReportCard, EducationalCard, GeneralCard, GeneralPhysicianCard, SmartFollowupCard, PhysicianFinalReportCard, PatientOnboardingCard, SOAPNoteCard, ClinicalSummaryCard, PrescriptionCard, PatientEducationCard } from './ResponseCards';
import './ChatInterface.css';

// Bootstrap command guidance - shown in frontend without calling backend (HTML formatted)
const BOOTSTRAP_GUIDANCE = {
  'diag': {
    title: '🩺 Patient Assessment & Diagnosis',
    summary: 'Start a structured symptom assessment with follow-up questions.',
    guidance: `
      <p style="margin: 0 0 12px 0; color: #475569;">To get the best assessment, please describe your symptoms in detail:</p>
      <ul style="margin: 0 0 12px 0; padding-left: 20px; color: #334155;">
        <li><strong>Main symptoms</strong> — What are you experiencing?</li>
        <li><strong>Duration</strong> — How long have you had these symptoms?</li>
        <li><strong>Severity</strong> — Rate your discomfort (mild/moderate/severe)</li>
      </ul>
    `,
    examples: [
      "I've had a persistent headache for 3 days, moderate pain on the right side, gets worse with bright light. I have a history of migraines.",
      "I have lower back pain for 5 days after lifting heavy objects. Pain is 6/10, worse with bending. No numbness or weakness.",
      "Feeling fatigued for 2 weeks with occasional dizziness. No fever. I'm 45 years old with no known conditions."
    ]
  },
  'triage': {
    title: '⚠️ Risk Assessment & Triage',
    summary: 'Rapid urgency check with red-flag screening.',
    guidance: `
      <p style="margin: 0 0 12px 0; color: #475569;">For an accurate risk assessment, please provide:</p>
      <ul style="margin: 0 0 12px 0; padding-left: 20px; color: #334155;">
        <li><strong>Current symptoms</strong> — What are you experiencing right now?</li>
        <li><strong>Onset</strong> — When did it start? (sudden or gradual)</li>
        <li><strong>Severity</strong> — How severe is it? (1-10 scale)</li>
      </ul>
      <div style="background: #fef2f2; border-radius: 8px; padding: 10px 12px; margin: 12px 0; border: 1px solid #fecaca;">
        <strong style="color: #dc2626; font-size: 0.85rem;">🚨 Red Flags to mention if present:</strong>
        <span style="color: #991b1b; font-size: 0.85rem;"> Chest pain, difficulty breathing, sudden severe headache, weakness on one side</span>
      </div>
    `,
    examples: [
      "Sharp chest pain started 2 hours ago, severity 7/10, radiating to left arm, feeling sweaty. I'm 55 years old with high blood pressure.",
      "Sudden severe headache, worst of my life, started 30 minutes ago. Feeling nauseous and sensitive to light.",
      "High fever 103°F for 2 days with severe body aches and difficulty breathing. Recently traveled abroad."
    ]
  },
  'radio': {
    title: '🩻 Medical Image Analysis',
    summary: 'Upload an image or report for clinical interpretation.',
    guidance: `
      <p style="margin: 0 0 12px 0; color: #475569;">To analyze your medical image:</p>
      <ol style="margin: 0 0 12px 0; padding-left: 20px; color: #334155;">
        <li><strong>Click the 📎 button</strong> to upload your image</li>
        <li><strong>Add context</strong> — What type of image and why was it taken?</li>
      </ol>
      <div style="display: flex; gap: 12px; margin: 12px 0; flex-wrap: wrap;">
        <div style="background: #eff6ff; border-radius: 6px; padding: 8px 10px; border: 1px solid #bfdbfe; flex: 1;">
          <strong style="color: #1e40af; font-size: 0.75rem;">🏥 Supported:</strong>
          <span style="color: #1d4ed8; font-size: 0.8rem;"> X-rays, CT, MRI, Ultrasound, ECG, Lab reports</span>
        </div>
      </div>
    `,
    examples: [
      "This is a chest X-ray taken yesterday. I've been having a persistent cough for 2 weeks and shortness of breath.",
      "Knee X-ray after a fall. Pain and swelling for 3 days, difficulty bearing weight.",
      "This is my blood test report. Please analyze the results and explain any abnormalities."
    ]
  },
  'soap': {
    title: '📋 Clinical Documentation (SOAP)',
    summary: 'Convert a visit or conversation into a SOAP note.',
    guidance: `
      <p style="margin: 0 0 12px 0; color: #475569;">Provide clinical details and I will generate a structured SOAP note with Subjective, Objective, Assessment, and Plan sections.</p>
    `,
    examples: [
      "The patient has diabetes since last 10 days. No complaints so far. Taking metformin 500mg twice daily. Blood sugar well controlled. Advised to continue medication and do blood test in 3 days. Follow up in one week.",
      "Patient presented with cough and sore throat for 3 days. No fever. Exam shows mild pharyngeal erythema. Lungs clear. Diagnosed with viral URI. Advised rest, fluids, OTC cough suppressant. Return if symptoms worsen.",
      "45-year-old male with hypertension for 2 years. On amlodipine 5mg daily. BP today 138/88. No headaches or dizziness. Advised salt reduction and exercise. Continue current medication. Follow up in 4 weeks."
    ]
  },
  'prescription': {
    title: '💊 Prescription & Medication Safety',
    summary: 'Generate prescriptions with safety checks.',
    guidance: `
      <p style="margin: 0 0 12px 0; color: #475569;">To generate a safe prescription, please provide:</p>
      <ul style="margin: 0 0 12px 0; padding-left: 20px; color: #334155;">
        <li><strong>Medication</strong> — drug name, dose, frequency</li>
        <li><strong>Diagnosis</strong> — reason for the medication</li>
      </ul>
    `,
    examples: [
      "Prescribe metformin 500mg twice daily for type 2 diabetes. Patient has no known allergies.",
      "Prescribe amoxicillin 500mg three times daily for 7 days for bacterial throat infection. No penicillin allergy.",
      "Prescribe ibuprofen 400mg three times daily for 5 days for acute lower back pain. Patient has no history of stomach ulcers."
    ]
  },
  education: {
    title: '📚 Patient Education',
    summary: 'Explain diagnosis, labs, or treatment in simple language.',
    guidance: `
      <p style="margin: 0 0 12px 0; color: #475569;">I can explain medical information in simple, easy-to-understand language.</p>
    `,
    examples: [
      "Explain what type 2 diabetes is and how metformin helps control it.",
      "My HbA1c is 7.2% and fasting glucose is 126 mg/dL. What do these numbers mean?",
      "I was diagnosed with hypertension. Explain what lifestyle changes I should make."
    ]
  },
  onboarding: {
    title: '👤 Patient Onboarding (Voice)',
    summary: 'Context-aware voice session to collect patient history.',
    guidance: `
      <div style="text-align: center; padding: 10px;">
        <p style="margin: 0 0 16px 0; color: #475569;">Click the button below to start a verified voice session for patient onboarding. I will ask you about your medical history and save it for your session context.</p>
      </div>
    `,
    isVoiceCard: true,
    examples: []
  }
};

const BOOTSTRAP_COMMANDS = {
  diag: {
    id: 'diag',
    caption: '🩺 Patient Assessment & Diagnosis',
    command: 'I want to start a new patient assessment and diagnosis.',
    isBootstrap: true,
    forceAgent: 'DoctorAgent'
  },
  triage: {
    id: 'triage',
    caption: '⚠️ Risk Assessment & Triage',
    command: 'I need a risk assessment and triage evaluation for my symptoms.',
    isBootstrap: true,
    forceAgent: 'TriageAgent'
  },
  radio: {
    id: 'radio',
    caption: '🩻 Medical Image Analysis',
    command: 'I want to analyze a medical image (X-ray, CT, MRI, or lab report).',
    isBootstrap: true,
    forceAgent: 'RadiologyAgent'
  },
  soap: {
    id: 'soap',
    caption: '📋 Clinical Documentation',
    command: 'Create a SOAP note from this consultation.',
    isBootstrap: true,
    forceAgent: 'ClinicalDocsAgent'
  },
  prescription: {
    id: 'prescription',
    caption: '💊 Prescription',
    command: 'Generate a safe prescription based on this medication request.',
    isBootstrap: true,
    forceAgent: 'PrescriptionAgent'
  },
  education: {
    id: 'education',
    caption: '📚 Patient Education',
    command: 'Explain this diagnosis and next steps in simple language.',
    isBootstrap: true,
    forceAgent: 'PatientEducationAgent'
  },
  onboarding: {
    id: 'onboarding',
    caption: '👤 Patient Onboarding',
    command: 'I want to start the patient onboarding process via voice.',
    isBootstrap: true,
    isVoice: true,
    forceAgent: 'PatientInfoAgent'
  }
};

const BACKEND_URL = import.meta.env.VITE_BACKEND_URL || 'http://localhost:3333';
const TRANSCRIBE_URL = `${BACKEND_URL}/audio/transcribe`;

const ChatInterface = () => {
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      content: `<div style="margin:0;">
        <span>Welcome to <strong>MedGemma</strong>. I am your clinical assistant. How can I help you today?</span>
      </div>`,
      agent: 'Dr. Clinify',
      suggestions: [
        BOOTSTRAP_COMMANDS.diag,
        BOOTSTRAP_COMMANDS.triage,
        BOOTSTRAP_COMMANDS.radio,
        BOOTSTRAP_COMMANDS.soap,
        BOOTSTRAP_COMMANDS.prescription,
        BOOTSTRAP_COMMANDS.education,
        BOOTSTRAP_COMMANDS.onboarding
      ]
    }
  ]);
  const [input, setInput] = useState('');
  const [selectedImage, setSelectedImage] = useState(null);
  const [imagePreview, setImagePreview] = useState(null);
  const [showImageOptions, setShowImageOptions] = useState(false);
  const [isConnected, setIsConnected] = useState(false);
  const [isConnecting, setIsConnecting] = useState(false);
  const [isProcessingFile, setIsProcessingFile] = useState(false);
  const [documentPages, setDocumentPages] = useState([]); // For multi-page PDFs
  const [currentPageIndex, setCurrentPageIndex] = useState(0);
  const [isRecording, setIsRecording] = useState(false);
  const [isTranscribing, setIsTranscribing] = useState(false);
  const [recordingSeconds, setRecordingSeconds] = useState(0);
  const [recordingMimeType, setRecordingMimeType] = useState('audio/webm');
  const [isAwaitingResponse, setIsAwaitingResponse] = useState(false);
  const [activeAgent, setActiveAgent] = useState(null); // Force agent for bootstrap commands
  const fileInputRef = useRef(null);
  const inputRef = useRef(null);
  const isUnmounting = useRef(false);
  const socketRef = useRef(null);
  const messagesEndRef = useRef(null);
  const mediaRecorderRef = useRef(null);
  const audioChunksRef = useRef([]);
  const mediaStreamRef = useRef(null);
  const recordingTimerRef = useRef(null);

  // Voice Agent Refs
  const voiceSocketRef = useRef(null);
  const audioContextRef = useRef(null);
  const audioWorkletNodeRef = useRef(null);
  const audioPlayerNodeRef = useRef(null);
  const isVoiceActive = useRef(false);
  const [voiceStatus, setVoiceStatus] = useState('idle'); // idle, connecting, listening, speaking

  useEffect(() => {
    isUnmounting.current = false;
    connectWebSocket();
    return () => {
      isUnmounting.current = true;
      if (socketRef.current) {
        socketRef.current.close();
        socketRef.current = null;
      }
      if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
        mediaRecorderRef.current.stop();
      }
      if (mediaStreamRef.current) {
        mediaStreamRef.current.getTracks().forEach(track => track.stop());
        mediaStreamRef.current = null;
      }
      if (recordingTimerRef.current) {
        clearInterval(recordingTimerRef.current);
        recordingTimerRef.current = null;
      }

      // Cleanup Voice Session
      stopVoiceSession();
    };
  }, []);


  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const connectWebSocket = () => {
    if (isUnmounting.current) return;

    if (socketRef.current && (socketRef.current.readyState === WebSocket.OPEN || socketRef.current.readyState === WebSocket.CONNECTING)) {
      return;
    }

    setIsConnecting(true);
    const wsUrl = BACKEND_URL.replace('http', 'ws');
    const ws = new WebSocket(`${wsUrl}/ws?session_id=demo_session&tenant_id=default`);

    ws.onopen = () => {
      if (isUnmounting.current) {
        ws.close();
        return;
      }
      console.log('Connected to WebSocket');
      setIsConnected(true);
      setIsConnecting(false);
    };

    ws.onmessage = (event) => {
      if (isUnmounting.current) return;
      try {
        const data = JSON.parse(event.data);
        if (data.type === 'response') {
          setIsAwaitingResponse(false);
          setMessages(prev => prev.filter(m => m.type !== 'ack'));

          // Normalize suggestions
          const suggestions = data.action_suggestions?.suggestions || data.suggestions || [];
          const newContent = data.formatted_response || data.response;

          // SPECIAL HANDLING FOR STAGE 2 UPDATES (Suggestions without new content)
          // If we receive suggestions but NO content (or empty string), 
          // we attach them to the LAST assistant message instead of creating a new bubble.
          if ((!newContent || newContent.trim() === "") && suggestions.length > 0) {
            console.log("Received async suggestions update:", suggestions);

            setMessages(prev => {
              // Polyfill-like behavior for findLastIndex
              let lastIdx = -1;
              for (let i = prev.length - 1; i >= 0; i--) {
                if (prev[i].role === 'assistant') {
                  lastIdx = i;
                  break;
                }
              }

              if (lastIdx !== -1) {
                console.log("Merging suggestions into message index:", lastIdx);
                // Clone the array
                const updated = [...prev];
                // Update the last message with new suggestions
                updated[lastIdx] = {
                  ...updated[lastIdx],
                  suggestions: suggestions
                };
                return updated;
              }
              // If no previous assistant message, fallback to default behavior
              return [...prev, {
                role: 'assistant',
                content: "",
                agent: data.agent,
                suggestions: suggestions
              }];
            });
          } else {
            // STANDARD BEHAVIOR: New Message
            setMessages(prev => [...prev, {
              role: 'assistant',
              content: newContent,
              agent: data.agent,
              suggestions: suggestions
            }]);
          }
        } else if (data.type === 'ack') {
          setMessages(prev => {
            const filtered = prev.filter(m => m.type !== 'ack');
            return [...filtered, {
              role: 'system',
              content: data.message,
              type: 'ack'
            }];
          });
        } else if (data.type === 'processing_cancelled') {
          setIsAwaitingResponse(false);
          setMessages(prev => prev.filter(m => m.type !== 'ack'));
        }
      } catch (e) {
        console.error('Error parsing message:', e);
      }
    };

    ws.onclose = () => {
      if (isUnmounting.current) return;
      console.log('WebSocket disconnected');
      setIsConnected(false);
      setIsConnecting(false);
      setIsAwaitingResponse(false);
      setTimeout(() => {
        if (!isUnmounting.current && (!socketRef.current || socketRef.current.readyState === WebSocket.CLOSED)) {
          connectWebSocket();
        }
      }, 3000);
    };

    ws.onerror = (error) => {
      if (isUnmounting.current) return;
      console.error('WebSocket error:', error);
      setIsConnected(false);
      setIsConnecting(false);
      setIsAwaitingResponse(false);
    };

    socketRef.current = ws;
  };

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  // Convert PDF to images
  const convertPdfToImages = async (file) => {
    const arrayBuffer = await file.arrayBuffer();
    const pdf = await pdfjsLib.getDocument({ data: arrayBuffer }).promise;
    const pages = [];

    for (let i = 1; i <= pdf.numPages; i++) {
      const page = await pdf.getPage(i);
      const scale = 2; // Higher scale for better quality
      const viewport = page.getViewport({ scale });

      const canvas = document.createElement('canvas');
      const context = canvas.getContext('2d');
      canvas.height = viewport.height;
      canvas.width = viewport.width;

      await page.render({ canvasContext: context, viewport }).promise;
      pages.push(canvas.toDataURL('image/png'));
    }

    return pages;
  };

  const handleFileSelect = async (e) => {
    const file = e.target.files[0];
    if (!file) return;

    const fileType = file.type;
    const fileName = file.name.toLowerCase();

    // Handle images directly
    if (fileType.startsWith('image/')) {
      setSelectedImage(file);
      const reader = new FileReader();
      reader.onloadend = () => {
        setImagePreview(reader.result);
        setDocumentPages([]);
        setShowImageOptions(true);
      };
      reader.readAsDataURL(file);
      return;
    }

    // Handle PDF files
    if (fileType === 'application/pdf' || fileName.endsWith('.pdf')) {
      setIsProcessingFile(true);
      try {
        const pages = await convertPdfToImages(file);
        if (pages.length > 0) {
          setSelectedImage(file);
          setDocumentPages(pages);
          setCurrentPageIndex(0);
          setImagePreview(pages[0]);
          setShowImageOptions(true);
        }
      } catch (error) {
        console.error('Error converting PDF:', error);
        alert('Failed to process PDF. Please try again or use an image file.');
      } finally {
        setIsProcessingFile(false);
      }
      return;
    }

    // Handle Word documents - show message to convert
    if (fileType === 'application/msword' ||
      fileType === 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' ||
      fileName.endsWith('.doc') || fileName.endsWith('.docx')) {
      alert('Word documents are not directly supported. Please convert to PDF first, or take a screenshot of the document.');
      return;
    }

    // Unsupported file type
    alert('Unsupported file type. Please upload an image (JPEG, PNG) or PDF file.');
  };

  const startRecording = async () => {
    if (isRecording || isTranscribing) return;
    try {
      if (!navigator.mediaDevices?.getUserMedia) {
        alert('Audio recording is not supported in this browser.');
        return;
      }
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      mediaStreamRef.current = stream;

      const supportedTypes = [
        'audio/webm;codecs=opus',
        'audio/ogg;codecs=opus',
        'audio/webm',
        'audio/ogg'
      ];
      const mimeType = supportedTypes.find(type => MediaRecorder.isTypeSupported(type)) || 'audio/webm';
      const mediaRecorder = new MediaRecorder(stream, { mimeType });
      setRecordingMimeType(mimeType);
      mediaRecorderRef.current = mediaRecorder;
      audioChunksRef.current = [];

      mediaRecorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          audioChunksRef.current.push(event.data);
        }
      };

      mediaRecorder.onstop = async () => {
        const audioBlob = new Blob(audioChunksRef.current, { type: mimeType });
        await transcribeAudio(audioBlob);
        if (mediaStreamRef.current) {
          mediaStreamRef.current.getTracks().forEach(track => track.stop());
          mediaStreamRef.current = null;
        }
      };

      mediaRecorder.start();
      setIsRecording(true);
      setRecordingSeconds(0);
      if (recordingTimerRef.current) {
        clearInterval(recordingTimerRef.current);
      }
      recordingTimerRef.current = setInterval(() => {
        setRecordingSeconds(prev => prev + 1);
      }, 1000);
    } catch (err) {
      console.error('Microphone access denied:', err);
      alert('Could not access microphone. Please check permissions.');
    }
  };

  const stopRecording = () => {
    if (mediaRecorderRef.current && isRecording) {
      mediaRecorderRef.current.stop();
      setIsRecording(false);
      setIsTranscribing(true);
      if (recordingTimerRef.current) {
        clearInterval(recordingTimerRef.current);
        recordingTimerRef.current = null;
      }
    }
  };

  const transcribeAudio = async (audioBlob) => {
    try {
      const formData = new FormData();
      const mimeType = recordingMimeType || audioBlob.type || 'audio/webm';
      const extension = mimeType.includes('ogg') ? 'ogg' : mimeType.includes('wav') ? 'wav' : 'webm';
      formData.append('file', audioBlob, `recording.${extension}`);

      const response = await fetch(TRANSCRIBE_URL, {
        method: 'POST',
        body: formData,
        headers: {
          Accept: 'application/json'
        }
      });

      if (!response.ok) {
        const errorText = await response.text();
        throw new Error(`Transcription failed (${response.status}): ${errorText}`);
      }

      const data = await response.json();
      console.log('Transcription response:', data);
      if (data.status === 'success' && data.transcript) {
        const transcript = data.transcript;
        console.log('Sending transcript to chat:', transcript);

        // Add user message to chat UI
        const userMsg = {
          role: 'user',
          content: `🎤 ${transcript}`, // Add microphone emoji to valid transcript
          timestamp: new Date().toISOString()
        };
        setMessages(prev => [...prev, userMsg]);

        // Send to WebSocket if connected
        if (socketRef.current && socketRef.current.readyState === WebSocket.OPEN) {
          setIsAwaitingResponse(true);
          const payload = {
            type: 'query',
            query: transcript,
            session_id: 'demo_session',
            user_id: 'demo_user',
            data: null,
            force_agent: activeAgent, // Pass forced agent
            timestamp: Date.now()
          };
          socketRef.current.send(JSON.stringify(payload));
          console.log('Sent transcript to WebSocket with agent:', activeAgent);
        }
        return;
      } else {
        console.log('Transcription returned but no transcript or status not success:', data);
        if (data.transcript === "") {
          alert('No speech detected or MedASR returned empty result. Please try again.');
        }
      }
    } catch (err) {
      console.error('Transcription failed:', err);
      alert('Transcription failed. Please try again or verify the MedASR service is running.');
    } finally {
      setIsTranscribing(false);
    }
  };

  const formatRecordingTime = (seconds) => {
    const mins = String(Math.floor(seconds / 60)).padStart(2, '0');
    const secs = String(seconds % 60).padStart(2, '0');
    return `${mins}:${secs}`;
  };

  // --- Voice Agent Logic ---

  const convertFloat32ToPCM = (inputData) => {
    const pcm16 = new Int16Array(inputData.length);
    for (let i = 0; i < inputData.length; i++) {
      pcm16[i] = inputData[i] * 0x7fff;
    }
    return pcm16.buffer;
  };

  const startVoiceSession = async () => {
    if (isVoiceActive.current) return;

    try {
      setVoiceStatus('connecting');

      // 1. Setup Audio Context & Worklets
      const audioContext = new AudioContext({ sampleRate: 24000 }); // ADK often uses 16k or 24k, let's match response
      audioContextRef.current = audioContext;

      // Load Worklets
      await audioContext.audioWorklet.addModule('/worklets/pcm-recorder-processor.js');
      await audioContext.audioWorklet.addModule('/worklets/pcm-player-processor.js');

      // 2. Setup Microphone (Recorder)
      const stream = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, sampleRate: 16000 } });
      const source = audioContext.createMediaStreamSource(stream);
      const recorderNode = new AudioWorkletNode(audioContext, 'pcm-recorder-processor');

      recorderNode.port.onmessage = (event) => {
        if (voiceSocketRef.current && voiceSocketRef.current.readyState === WebSocket.OPEN) {
          // Convert float32 to int16 PCM
          const pcmData = convertFloat32ToPCM(event.data);
          // Send as binary
          voiceSocketRef.current.send(pcmData);
        }
      };

      source.connect(recorderNode);
      // Keep references to clean up
      audioWorkletNodeRef.current = { source, node: recorderNode, stream };

      // 3. Setup Player
      const playerNode = new AudioWorkletNode(audioContext, 'pcm-player-processor');
      playerNode.connect(audioContext.destination);
      audioPlayerNodeRef.current = playerNode;

      // 4. Connect WebSocket
      const userId = 'demo_user'; // Consistent with other parts
      const sessionId = 'voice-' + Math.random().toString(36).substring(7);

      const wsUrl = `ws://${window.location.host.split(':')[0]}:3333/ws/voice?user_id=${userId}&session_id=${sessionId}`;
      const ws = new WebSocket(wsUrl);

      ws.onopen = () => {
        console.log("Voice WebSocket Open");
        setVoiceStatus('listening');
        isVoiceActive.current = true;

        // Send initial bootstrap command
        const bootstrapMsg = JSON.stringify({
          type: "text",
          text: "Context: You are the Patient Onboarding Agent. Your goal is to collect patient history. Please introduce yourself and ask for my name."
        });
        ws.send(bootstrapMsg);
      };

      ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        if (data.outputTranscription && data.outputTranscription.text) {
          setVoiceStatus('speaking');
        }

        // Play audio if present
        if (data.content && data.content.parts) {
          data.content.parts.forEach(part => {
            if (part.inlineData && part.inlineData.data) {
              // Decode Base64
              const binaryString = window.atob(part.inlineData.data);
              const len = binaryString.length;
              const bytes = new Uint8Array(len);
              for (let i = 0; i < len; i++) {
                bytes[i] = binaryString.charCodeAt(i);
              }
              // Send to player worklet
              if (audioPlayerNodeRef.current) {
                audioPlayerNodeRef.current.port.postMessage(bytes.buffer);
              }
            }
          });
        }

        if (data.turnComplete) {
          setVoiceStatus('listening');
        }
      };

      ws.onclose = () => {
        console.log("Voice WebSocket Closed");
        stopVoiceSession();
      };

      voiceSocketRef.current = ws;

    } catch (e) {
      console.error("Failed to start voice session:", e);
      alert("Could not start voice session. Check console.");
      setVoiceStatus('idle');
    }
  };

  const stopVoiceSession = () => {
    isVoiceActive.current = false;
    setVoiceStatus('idle');

    if (voiceSocketRef.current) {
      voiceSocketRef.current.close();
      voiceSocketRef.current = null;
    }

    if (audioWorkletNodeRef.current) {
      const { stream, node } = audioWorkletNodeRef.current;
      stream.getTracks().forEach(t => t.stop());
      node.disconnect();
      audioWorkletNodeRef.current = null;
    }

    if (audioPlayerNodeRef.current) {
      audioPlayerNodeRef.current.disconnect();
      audioPlayerNodeRef.current = null;
    }

    if (audioContextRef.current) {
      audioContextRef.current.close();
      audioContextRef.current = null;
    }
  };

  const removeImage = () => {
    setSelectedImage(null);
    setImagePreview(null);
    setShowImageOptions(false);
    setDocumentPages([]);
    setCurrentPageIndex(0);
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  // Navigate multi-page documents
  const goToPage = (index) => {
    if (index >= 0 && index < documentPages.length) {
      setCurrentPageIndex(index);
      setImagePreview(documentPages[index]);
    }
  };

  const handleImageAnalysis = (analysisType) => {
    if (!selectedImage || !imagePreview || !isConnected) return;

    const command = analysisType === 'radiology'
      ? 'Analyze this as a radiological image (X-ray, CT, MRI)'
      : 'Analyze this as a lab report (ECG, Blood work, Test results)';

    const displayCaption = analysisType === 'radiology'
      ? '🩻 Radiology Analysis'
      : '🔬 Lab Report Analysis';

    // Add user message with image
    const userMsg = {
      role: 'user',
      content: displayCaption,
      image: imagePreview
    };
    setMessages(prev => [...prev, userMsg]);

    // Send to backend with image and command
    if (socketRef.current) {
      setIsAwaitingResponse(true);
      const payload = {
        type: 'query',
        query: command,
        user_id: 'demo_user',
        data: {
          image_b64: imagePreview,
          mime_type: selectedImage.type
        },
        timestamp: Date.now()
      };
      socketRef.current.send(JSON.stringify(payload));
    }

    // Clear image state
    removeImage();
  };

  const handleSend = async (e) => {
    e.preventDefault();
    if ((!input.trim() && !selectedImage) || !isConnected || isTranscribing) return;

    const currentInput = input;
    const currentImage = imagePreview;

    const userMsg = {
      role: 'user',
      content: currentInput || "Uploaded a medical image for analysis.",
      image: currentImage
    };
    setMessages(prev => [...prev, userMsg]);

    if (socketRef.current) {
      setIsAwaitingResponse(true);
      const payload = {
        type: 'query',
        query: currentInput,
        user_id: 'demo_user',
        data: currentImage ? {
          image_b64: currentImage,
          mime_type: selectedImage.type
        } : null,
        force_agent: activeAgent, // Pass forced agent from bootstrap selection
        timestamp: Date.now()
      };
      console.log('Sending with force_agent:', activeAgent);
      socketRef.current.send(JSON.stringify(payload));
    }

    setInput('');
    removeImage();
  };

  const getAgentAvatar = (agentName) => {
    if (!agentName) return 'http://localhost:3333/static/agents/dr_generic.png';
    const name = agentName.toLowerCase();
    if (name.includes('clinify')) return 'http://localhost:3333/static/agents/dr_clinify.png';
    if (name.includes('beat')) return 'http://localhost:3333/static/agents/dr_beat.png';
    if (name.includes('bone')) return 'http://localhost:3333/static/agents/dr_bone.png';
    if (name.includes('ray')) return 'http://localhost:3333/static/agents/dr_ray.png';
    if (name.includes('neuron')) return 'http://localhost:3333/static/agents/dr_neuron.png';
    if (name.includes('lens')) return 'http://localhost:3333/static/agents/dr_lens.png';
    if (name.includes('skin')) return 'http://localhost:3333/static/agents/dr_skin.png';
    if (name.includes('breath')) return 'http://localhost:3333/static/agents/dr_breath.png';
    if (name.includes('gut')) return 'http://localhost:3333/static/agents/dr_gut.png';
    if (name.includes('kiddo')) return 'http://localhost:3333/static/agents/dr_kiddo.png';
    if (name.includes('synapse')) return 'http://localhost:3333/static/agents/dr_synapse.png';
    if (name.includes('insight')) return 'http://localhost:3333/static/agents/dr_insight.png';
    return 'http://localhost:3333/static/agents/dr_generic.png';
  };

  const handleSuggestionClick = (suggestion) => {
    if (!isConnected) return;

    // Check if this is a bootstrap command that needs guidance
    if (suggestion.isBootstrap && BOOTSTRAP_GUIDANCE[suggestion.id]) {
      const guidance = BOOTSTRAP_GUIDANCE[suggestion.id];

      // Set the forced agent for subsequent queries
      // Set the forced agent for subsequent queries
      if (suggestion.forceAgent) {
        setActiveAgent(suggestion.forceAgent);
        console.log('Set active agent to:', suggestion.forceAgent);
      }

      // VOICE BOOTSTRAP HANDLING
      if (suggestion.isVoice) {
        const guidanceMsg = {
          role: 'assistant',
          content: `
              <div style="margin:0;">
                <div style="background: linear-gradient(135deg, #4f46e5 0%, #818cf8 100%); border-radius: 12px; padding: 20px; color: white; box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);">
                   <div style="display: flex; align-items: center; gap: 12px; margin-bottom: 12px;">
                      <div style="background: rgba(255,255,255,0.2); padding: 8px; border-radius: 50%;">
                         <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                           <path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"></path>
                           <path d="M19 10v2a7 7 0 0 1-14 0v-2"></path>
                         </svg>
                      </div>
                      <h3 style="margin: 0; font-size: 1.2rem; font-weight: 600;">${guidance.title}</h3>
                   </div>
                   <p style="margin: 0 0 20px 0; line-height: 1.5; opacity: 0.9;">${guidance.summary}</p>
                   
                   ${suggestion.id === 'onboarding' ? `
                     <button id="btn-start-voice-${Date.now()}" class="voice-start-btn" style="
                        background: white; 
                        color: #4f46e5; 
                        border: none; 
                        padding: 12px 24px; 
                        border-radius: 30px; 
                        font-weight: 600; 
                        cursor: pointer; 
                        display: flex; 
                        align-items: center; 
                        gap: 8px;
                        transition: transform 0.2s;
                     ">
                        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                          <path d="M12 2a3 3 0 0 1 3 3v7a3 3 0 0 1-6 0V5a3 3 0 0 1 3-3z"></path>
                          <path d="M19 10v2a7 7 0 0 1-14 0v-2"></path>
                        </svg>
                        Start Voice Session
                     </button>
                   ` : ''}
                </div>
              </div>
            `,
          agent: 'Dr. Clinify',
          isGuidance: true,
          bootstrapId: suggestion.id,
          isVoiceGuidance: true
        };

        setMessages(prev => [...prev, { role: 'user', content: suggestion.caption }, guidanceMsg]);

        // Hack to attach event listener after render because of dangerouslySetInnerHTML
        setTimeout(() => {
          const btns = document.getElementsByClassName('voice-start-btn');
          for (let btn of btns) {
            btn.onclick = (e) => {
              e.target.innerHTML = 'Connecting...';
              e.target.disabled = true;
              startVoiceSession();
            };
          }
        }, 100);

        return;
      }

      // Add user's selection as a message

      // Add user's selection as a message
      const userMsg = {
        role: 'user',
        content: suggestion.caption,
      };

      // Add guidance message from assistant (frontend only, no backend call)
      const guidanceMsg = {
        role: 'assistant',
        content: `<div style="margin:0;">
          <div style="background: linear-gradient(135deg, #f0f9ff 0%, #e0f2fe 100%); border-radius: 12px; padding: 16px; border-left: 4px solid #0284c7;">
            <h3 style="margin: 0 0 12px 0; color: #0369a1; font-size: 1.1rem;">${guidance.title}</h3>
            <div style="color: #334155; font-size: 0.9rem; line-height: 1.6; white-space: pre-line;">${guidance.guidance}</div>
          </div>
        </div>`,
        agent: 'Dr. Clinify',
        isGuidance: true,
        examples: guidance.examples || [],
        bootstrapId: suggestion.id
      };

      setMessages(prev => [...prev, userMsg, guidanceMsg]);
      setInput(''); // Clear input and let user type their symptoms
      return;
    }

    // Regular suggestion - send to backend
    const userMsg = {
      role: 'user',
      content: suggestion.caption || suggestion.command,
    };
    setMessages(prev => [...prev, userMsg]);

    // Send to backend
    if (socketRef.current) {
      setIsAwaitingResponse(true);
      const payload = {
        type: 'query',
        query: suggestion.command,
        user_id: 'demo_user',
        timestamp: Date.now()
      };
      socketRef.current.send(JSON.stringify(payload));
    }
  };

  return (
    <div className="chat-container">
      <div className="chat-header">
        <h1>MedGemma Agent</h1>
        <div className={`status-indicator ${isConnected ? 'connected' : 'disconnected'}`}>
          {isConnected ? 'Online' : isConnecting ? 'Connecting...' : 'Offline'}
        </div>
      </div>

      <div className="messages-area">
        {messages.map((msg, index) => (
          <div key={index} className="message-wrapper">
            <div className={`message ${msg.role}`} data-type={msg.type}>
              <div className="message-icon">
                {msg.role === 'user' ? (
                  <User size={20} />
                ) : msg.role === 'assistant' ? (
                  <img
                    src={getAgentAvatar(msg.agent)}
                    alt={msg.agent || "AI"}
                    className="agent-avatar"
                    onError={(e) => {
                      e.target.onerror = null;
                      e.target.src = 'http://localhost:3333/static/agents/dr_generic.png';
                    }}
                  />
                ) : (
                  <Bot size={20} />
                )}
              </div>
              <div className="message-content">
                {msg.agent && <div className="agent-badge">{msg.agent}</div>}
                {msg.image && (
                  <div className="message-image">
                    <img src={msg.image} alt="User uploaded medical" />
                  </div>
                )}

                {/* Dynamic Content Rendering */}
                {(() => {
                  // Try to parse content if it's a JSON string
                  let content = msg.content;
                  if (typeof content === 'string' && (content.startsWith('{') || content.trim().startsWith('{'))) {
                    try {
                      content = JSON.parse(content);
                    } catch (e) {
                      // Not JSON, keep as string
                    }
                  }

                  if (typeof content === 'object' && content !== null && content.response_type) {
                    // It's a structured response!
                    const T = content.response_type.toLowerCase();
                    if (T === 'assessment') {
                      return <AssessmentCard data={content} />;
                    } else if (T === 'diagnosis') {
                      return <DiagnosisCard data={content} />;
                    } else if (T === 'media') {
                      return <MediaCard data={content} />;
                    } else if (T === 'lab_report') {
                      return <LabReportCard data={content} />;
                    } else if (T === 'radiology') {
                      return <RadiologyCard data={content} />;
                    } else if (T === 'triage' || T === 'triage_consult') {
                      return <TriageCard data={content} />;
                    } else if (T === 'triage_final_report') {
                      return <TriageFinalReportCard data={content} />;
                    } else if (T === 'educational') {
                      return <EducationalCard data={content} />;
                    } else if (T === 'general_physician') {
                      return <GeneralPhysicianCard data={content} />;
                    } else if (T === 'physician_final_report') {
                      return <PhysicianFinalReportCard data={content} />;
                    } else if (T === 'patient_onboarding') {
                      return <PatientOnboardingCard data={content} />;
                    } else if (T === 'soap_note') {
                      return <SOAPNoteCard data={content} />;
                    } else if (T === 'clinical_summary') {
                      return <ClinicalSummaryCard data={content} />;
                    } else if (T === 'prescription') {
                      return <PrescriptionCard data={content} />;
                    } else if (T === 'patient_education') {
                      return <PatientEducationCard data={content} />;
                    } else if (T === 'smart_followup') {
                      return <SmartFollowupCard data={content} onSuggestionClick={handleSuggestionClick} />;
                    } else if (T === 'general') {
                      return <GeneralCard data={content} />;
                    }
                    // Fallback for unknown types
                    return <GeneralCard data={{ content: JSON.stringify(content) }} />;
                  }

                  // Legacy HTML rendering
                  return <div dangerouslySetInnerHTML={{ __html: msg.content }} />;
                })()}
              </div>
            </div>

            {/* Render clickable examples for guidance messages */}
            {msg.role === 'assistant' && msg.isGuidance && msg.examples && msg.examples.length > 0 && (
              <div className="examples-container" style={{ marginLeft: '52px', marginTop: '12px' }}>
                <div style={{ fontSize: '0.8rem', color: '#64748b', marginBottom: '8px', fontWeight: '600' }}>
                  💡 Try an example:
                </div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                  {msg.examples.map((example, eIndex) => (
                    <button
                      key={eIndex}
                      className="example-button"
                      onClick={() => {
                        // Add as user message and send to backend
                        const userMsg = {
                          role: 'user',
                          content: example,
                        };
                        setMessages(prev => [...prev, userMsg]);

                        // Send to backend with forced agent
                        if (socketRef.current) {
                          setIsAwaitingResponse(true);
                          const payload = {
                            type: 'query',
                            query: example,
                            user_id: 'demo_user',
                            force_agent: activeAgent,
                            timestamp: Date.now()
                          };
                          console.log('Sending example with force_agent:', activeAgent);
                          socketRef.current.send(JSON.stringify(payload));
                        }
                      }}
                      style={{
                        textAlign: 'left',
                        padding: '10px 14px',
                        borderRadius: '8px',
                        border: '1px solid #e2e8f0',
                        background: '#f8fafc',
                        cursor: 'pointer',
                        fontSize: '0.85rem',
                        color: '#334155',
                        lineHeight: '1.4',
                        transition: 'all 0.15s ease'
                      }}
                      onMouseOver={(e) => {
                        e.target.style.background = '#e0f2fe';
                        e.target.style.borderColor = '#93c5fd';
                      }}
                      onMouseOut={(e) => {
                        e.target.style.background = '#f8fafc';
                        e.target.style.borderColor = '#e2e8f0';
                      }}
                    >
                      "{example}"
                    </button>
                  ))}
                </div>
              </div>
            )}

            {msg.role === 'assistant' && msg.suggestions && msg.suggestions.length > 0 && (
              (() => {
                // Check if this is the most recent assistant message
                const isLastAssistantMessage = messages
                  .slice(index + 1)
                  .every(m => m.role !== 'assistant');

                if (isLastAssistantMessage) {
                  const hasBootstrap = msg.suggestions.some(s => s.isBootstrap);
                  if (hasBootstrap) {
                    return (
                      <div className="bootstrap-grid">
                        {msg.suggestions.map((suggestion, sIndex) => {
                          const meta = BOOTSTRAP_GUIDANCE[suggestion.id];
                          return (
                            <button
                              key={sIndex}
                              className="bootstrap-card"
                              onClick={() => handleSuggestionClick(suggestion)}
                            >
                              <div className="bootstrap-title">{meta?.title || suggestion.caption}</div>
                              <div className="bootstrap-summary">{meta?.summary}</div>
                              <div className="bootstrap-cta">Select</div>
                            </button>
                          );
                        })}
                      </div>
                    );
                  }
                  return (
                    <div className="suggestions-container">
                      {msg.suggestions.map((suggestion, sIndex) => (
                        <button
                          key={sIndex}
                          className="suggestion-button"
                          onClick={() => handleSuggestionClick(suggestion)}
                        >
                          {suggestion.caption || suggestion.command}
                        </button>
                      ))}
                    </div>
                  );
                }
                return null;
              })()
            )}
          </div>
        ))}
        <div ref={messagesEndRef} />
      </div>

      <div className="input-container">
        {isAwaitingResponse && (
          <div className="response-waiting">
            <div className="response-loader" />
            <div>
              <div className="response-title">Processing request</div>
              <div className="response-subtitle">MedGemma is generating a response…</div>
            </div>
          </div>
        )}
        {isRecording && (
          <div className="recording-indicator">
            <div className="recording-dot" />
            <div className="recording-wave">
              <span />
              <span />
              <span />
              <span />
            </div>
            <div className="recording-text">
              Recording… {formatRecordingTime(recordingSeconds)}
            </div>
            <button
              type="button"
              className="recording-stop-button"
              onClick={stopRecording}
            >
              Stop
            </button>
          </div>
        )}
        {isTranscribing && (
          <div className="processing-indicator">
            <Loader2 size={20} className="spin" />
            <span>Transcribing audio...</span>
          </div>
        )}
        {isProcessingFile && (
          <div className="processing-indicator">
            <Loader2 size={20} className="spin" />
            <span>Converting document to images...</span>
          </div>
        )}

        {imagePreview && showImageOptions && (
          <div className="image-preview-bar">
            <div className="preview-container">
              <img src={imagePreview} alt="Preview" />
              <button className="remove-image" onClick={removeImage}>
                <X size={14} />
              </button>
              {documentPages.length > 1 && (
                <div className="page-navigation">
                  <button
                    className="page-nav-btn"
                    onClick={() => goToPage(currentPageIndex - 1)}
                    disabled={currentPageIndex === 0}
                  >
                    ‹
                  </button>
                  <span className="page-indicator">
                    {currentPageIndex + 1} / {documentPages.length}
                  </span>
                  <button
                    className="page-nav-btn"
                    onClick={() => goToPage(currentPageIndex + 1)}
                    disabled={currentPageIndex === documentPages.length - 1}
                  >
                    ›
                  </button>
                </div>
              )}
            </div>
            <div className="image-analysis-options">
              <span className="options-label">
                {documentPages.length > 1
                  ? `Select analysis type (Page ${currentPageIndex + 1} of ${documentPages.length}):`
                  : 'Select analysis type:'}
              </span>
              <div className="analysis-buttons">
                <button
                  className="analysis-type-btn radiology"
                  onClick={() => handleImageAnalysis('radiology')}
                  disabled={!isConnected}
                >
                  🩻 Radiology Analysis
                  <span className="btn-subtitle">X-ray, CT, MRI, Ultrasound</span>
                </button>
                <button
                  className="analysis-type-btn lab"
                  onClick={() => handleImageAnalysis('lab')}
                  disabled={!isConnected}
                >
                  🔬 Lab Report Analysis
                  <span className="btn-subtitle">ECG, Blood work, Test results</span>
                </button>
              </div>
            </div>
          </div>
        )}

        <form className="input-area" onSubmit={handleSend}>
          <input
            type="file"
            ref={fileInputRef}
            onChange={handleFileSelect}
            accept="image/*,.pdf,.doc,.docx,application/pdf,application/msword,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            style={{ display: 'none' }}
          />
          <button
            type="button"
            className="icon-button"
            onClick={() => fileInputRef.current?.click()}
            disabled={!isConnected}
          >
            <ImageIcon size={20} />
          </button>
          <button
            type="button"
            className={`icon-button ${isRecording ? 'recording' : ''}`}
            onClick={isRecording ? stopRecording : startRecording}
            disabled={!isConnected || isTranscribing}
            title={isRecording ? 'Stop recording' : 'Start recording'}
          >
            {isRecording ? <MicOff size={20} /> : <Mic size={20} />}
          </button>

          <input
            ref={inputRef}
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={isConnected ? (isRecording ? "Recording... click mic to stop" : "Ask about symptoms or upload an image...") : "Connecting..."}
            disabled={!isConnected || isTranscribing}
          />
          <select
            className="bootstrap-select"
            defaultValue=""
            onChange={(e) => {
              const value = e.target.value;
              if (!value) return;
              const selection = BOOTSTRAP_COMMANDS[value];
              if (selection) {
                handleSuggestionClick(selection);
              }
              e.target.value = "";
            }}
            disabled={!isConnected || isTranscribing}
          >
            <option value="" disabled>Quick actions</option>
            <option value="diag">🩺 Patient Assessment & Diagnosis</option>
            <option value="triage">⚠️ Risk Assessment & Triage</option>
            <option value="radio">🩻 Medical Image Analysis</option>
            <option value="soap">📋 Clinical Documentation</option>
            <option value="prescription">💊 Prescription</option>
            <option value="education">📚 Patient Education</option>
          </select>
          <button type="submit" disabled={!isConnected || (!input.trim() && !selectedImage) || isTranscribing}>
            <Send size={20} />
          </button>
        </form>
      </div>
    </div>
  );
};

export default ChatInterface;
