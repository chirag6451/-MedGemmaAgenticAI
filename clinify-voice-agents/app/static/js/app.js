/**
 * app.js: JS code for the ADK Bidi-streaming demo app.
 */

/**
 * WebSocket handling
 */

// Connect the server with a WebSocket connection
const userId = "demo-user";
const sessionId = "demo-session-" + Math.random().toString(36).substring(7);
let websocket = null;
let is_audio = false;

// Build WebSocket URL
function getWebSocketUrl() {
  // Use wss:// for HTTPS pages, ws:// for HTTP (localhost development)
  const wsProtocol = window.location.protocol === "https:" ? "wss:" : "ws:";
  const baseUrl = wsProtocol + "//" + window.location.host + "/ws/" + userId + "/" + sessionId;
  return baseUrl;
}

// Get DOM elements
const messageForm = document.getElementById("messageForm");
const messageInput = document.getElementById("message");
const messagesDiv = document.getElementById("messages");
const statusIndicator = document.getElementById("statusIndicator");
const statusText = document.getElementById("statusText");
const connectionBadge = document.getElementById("connectionBadge");
const voiceAnimationContainer = document.getElementById("voiceAnimationContainer");
const voiceStatusTitle = document.getElementById("voiceStatusTitle");
const voiceStatusSubtitle = document.getElementById("voiceStatusSubtitle");
let currentMessageId = null;
let currentBubbleElement = null;
let currentInputTranscriptionId = null;
let currentInputTranscriptionElement = null;
let currentOutputTranscriptionId = null;
let currentOutputTranscriptionElement = null;
let inputTranscriptionFinished = false; // Track if input transcription is complete for this turn

// Helper function to clean spaces between CJK characters
// Removes spaces between Japanese/Chinese/Korean characters while preserving spaces around Latin text
function cleanCJKSpaces(text) {
  // CJK Unicode ranges: Hiragana, Katakana, Kanji, CJK Unified Ideographs, Fullwidth forms
  const cjkPattern = /[\u3000-\u303f\u3040-\u309f\u30a0-\u30ff\u4e00-\u9faf\uff00-\uffef]/;

  // Remove spaces between two CJK characters
  return text.replace(/(\S)\s+(?=\S)/g, (match, char1) => {
    // Get the character after the space(s)
    const nextCharMatch = text.match(new RegExp(char1 + '\\s+(.)', 'g'));
    if (nextCharMatch && nextCharMatch.length > 0) {
      const char2 = nextCharMatch[0].slice(-1);
      // If both characters are CJK, remove the space
      if (cjkPattern.test(char1) && cjkPattern.test(char2)) {
        return char1;
      }
    }
    return match;
  });
}

// Console logging - simplified to browser console only
function addConsoleEntry(type, content, data = null, emoji = null, author = null, isAudio = false) {
  // Log to browser console for debugging
  const prefix = type === 'outgoing' ? '↑' : type === 'incoming' ? '↓' : '⚠';
  console.log(`${prefix} [${type}] ${content}`, data || '');
}

// Update connection status UI
function updateConnectionStatus(connected) {
  if (connected) {
    statusIndicator.classList.add("connected");
    statusIndicator.classList.remove("error");
    statusText.textContent = "Connected";
    if (connectionBadge) {
      connectionBadge.innerHTML = '<i class="bi bi-wifi"></i><span>Connected to ADK</span>';
    }
  } else {
    statusIndicator.classList.remove("connected");
    statusIndicator.classList.add("error");
    statusText.textContent = "Disconnected";
    if (connectionBadge) {
      connectionBadge.innerHTML = '<i class="bi bi-wifi-off"></i><span>Disconnected</span>';
    }
  }
}

// Update voice animation state
function updateVoiceState(state) {
  if (!voiceAnimationContainer) return;

  voiceAnimationContainer.classList.remove('active', 'speaking');

  if (state === 'listening') {
    voiceAnimationContainer.classList.add('active');
    if (voiceStatusTitle) voiceStatusTitle.textContent = 'Listening...';
    if (voiceStatusSubtitle) voiceStatusSubtitle.textContent = 'Speak now - I\'m listening';
  } else if (state === 'speaking') {
    voiceAnimationContainer.classList.add('active', 'speaking');
    if (voiceStatusTitle) voiceStatusTitle.textContent = 'Speaking...';
    if (voiceStatusSubtitle) voiceStatusSubtitle.textContent = 'Agent is responding';
  } else {
    if (voiceStatusTitle) voiceStatusTitle.textContent = 'Ready to Listen';
    if (voiceStatusSubtitle) voiceStatusSubtitle.textContent = 'Click "Start Voice" to begin speaking';
  }
}

// Create a message bubble element with new UI structure
function createMessageBubble(text, isUser, isPartial = false) {
  const messageDiv = document.createElement("div");
  messageDiv.className = `message ${isUser ? "user" : "agent"}`;

  // Avatar
  const avatarDiv = document.createElement("div");
  avatarDiv.className = `message-avatar ${isUser ? "user" : "agent"}`;
  const avatarIcon = document.createElement("i");
  avatarIcon.className = isUser ? "bi bi-person-fill" : "bi bi-robot";
  avatarDiv.appendChild(avatarIcon);

  // Content wrapper
  const contentDiv = document.createElement("div");
  contentDiv.className = "message-content";

  // Bubble
  const bubbleDiv = document.createElement("div");
  bubbleDiv.className = "message-bubble";
  bubbleDiv.textContent = text;

  // Add typing indicator for partial messages
  if (isPartial && !isUser) {
    const typingSpan = document.createElement("span");
    typingSpan.className = "typing-indicator";
    typingSpan.textContent = " ...";
    bubbleDiv.appendChild(typingSpan);
  }

  contentDiv.appendChild(bubbleDiv);
  messageDiv.appendChild(avatarDiv);
  messageDiv.appendChild(contentDiv);

  return messageDiv;
}

// Create an image message bubble element
function createImageBubble(imageDataUrl, isUser) {
  const messageDiv = document.createElement("div");
  messageDiv.className = `message ${isUser ? "user" : "agent"}`;

  // Avatar
  const avatarDiv = document.createElement("div");
  avatarDiv.className = `message-avatar ${isUser ? "user" : "agent"}`;
  const avatarIcon = document.createElement("i");
  avatarIcon.className = isUser ? "bi bi-person-fill" : "bi bi-robot";
  avatarDiv.appendChild(avatarIcon);

  // Content wrapper
  const contentDiv = document.createElement("div");
  contentDiv.className = "message-content";

  // Bubble with image
  const bubbleDiv = document.createElement("div");
  bubbleDiv.className = "message-bubble";

  const img = document.createElement("img");
  img.src = imageDataUrl;
  img.className = "message-image";
  img.alt = "Uploaded image";

  bubbleDiv.appendChild(img);
  contentDiv.appendChild(bubbleDiv);
  messageDiv.appendChild(avatarDiv);
  messageDiv.appendChild(contentDiv);

  return messageDiv;
}

// Update existing message bubble text
function updateMessageBubble(element, text, isPartial = false) {
  const textElement = element.querySelector(".message-bubble");
  if (!textElement) return;

  // Remove existing typing indicator
  const existingIndicator = textElement.querySelector(".typing-indicator");
  if (existingIndicator) {
    existingIndicator.remove();
  }

  textElement.textContent = text;

  // Add typing indicator for partial messages
  if (isPartial) {
    const typingSpan = document.createElement("span");
    typingSpan.className = "typing-indicator";
    typingSpan.textContent = " ...";
    textElement.appendChild(typingSpan);
  }
}

// Add a system message
function addSystemMessage(text) {
  const messageDiv = document.createElement("div");
  messageDiv.className = "system-message";
  messageDiv.textContent = text;
  messagesDiv.appendChild(messageDiv);
  scrollToBottom();
}

// Scroll to bottom of messages
function scrollToBottom() {
  messagesDiv.scrollTop = messagesDiv.scrollHeight;
}

// Sanitize event data for console display (replace large audio data with summary)
function sanitizeEventForDisplay(event) {
  // Deep clone the event object
  const sanitized = JSON.parse(JSON.stringify(event));

  // Check for audio data in content.parts
  if (sanitized.content && sanitized.content.parts) {
    sanitized.content.parts = sanitized.content.parts.map(part => {
      if (part.inlineData && part.inlineData.data) {
        // Calculate byte size (base64 string length / 4 * 3, roughly)
        const byteSize = Math.floor(part.inlineData.data.length * 0.75);
        return {
          ...part,
          inlineData: {
            ...part.inlineData,
            data: `(${byteSize.toLocaleString()} bytes)`
          }
        };
      }
      return part;
    });
  }

  return sanitized;
}

// WebSocket handlers
function connectWebsocket() {
  // Connect websocket
  const ws_url = getWebSocketUrl();
  websocket = new WebSocket(ws_url);

  // Handle connection open
  websocket.onopen = function () {
    console.log("WebSocket connection opened.");
    updateConnectionStatus(true);
    addSystemMessage("Connected to ADK streaming server");

    // Log to console
    addConsoleEntry('incoming', 'WebSocket Connected', {
      userId: userId,
      sessionId: sessionId,
      url: ws_url
    }, '🔌', 'system');

    // Enable the Send button
    // Enable the Send button
    document.getElementById("sendButton").disabled = false;
    addSubmitHandler();

    // Send initial context to the agent
    sendMessage("Context: You are the Patient Onboarding Agent. Your goal is to collect patient history. Please introduce yourself and ask for my name.");
  };

  // Handle incoming messages
  websocket.onmessage = function (event) {
    // Parse the incoming ADK Event
    const adkEvent = JSON.parse(event.data);
    console.log("[AGENT TO CLIENT] ", adkEvent);

    // Log to console panel
    let eventSummary = 'Event';
    let eventEmoji = '📨'; // Default emoji
    const author = adkEvent.author || 'system';

    if (adkEvent.turnComplete) {
      eventSummary = 'Turn Complete';
      eventEmoji = '✅';
    } else if (adkEvent.interrupted) {
      eventSummary = 'Interrupted';
      eventEmoji = '⏸️';
    } else if (adkEvent.inputTranscription) {
      // Show transcription text in summary
      const transcriptionText = adkEvent.inputTranscription.text || '';
      const truncated = transcriptionText.length > 60
        ? transcriptionText.substring(0, 60) + '...'
        : transcriptionText;
      eventSummary = `Input Transcription: "${truncated}"`;
      eventEmoji = '📝';
    } else if (adkEvent.outputTranscription) {
      // Show transcription text in summary
      const transcriptionText = adkEvent.outputTranscription.text || '';
      const truncated = transcriptionText.length > 60
        ? transcriptionText.substring(0, 60) + '...'
        : transcriptionText;
      eventSummary = `Output Transcription: "${truncated}"`;
      eventEmoji = '📝';
    } else if (adkEvent.usageMetadata) {
      // Show token usage information
      const usage = adkEvent.usageMetadata;
      const promptTokens = usage.promptTokenCount || 0;
      const responseTokens = usage.candidatesTokenCount || 0;
      const totalTokens = usage.totalTokenCount || 0;
      eventSummary = `Token Usage: ${totalTokens.toLocaleString()} total (${promptTokens.toLocaleString()} prompt + ${responseTokens.toLocaleString()} response)`;
      eventEmoji = '📊';
    } else if (adkEvent.content && adkEvent.content.parts) {
      const hasText = adkEvent.content.parts.some(p => p.text);
      const hasAudio = adkEvent.content.parts.some(p => p.inlineData);
      const hasExecutableCode = adkEvent.content.parts.some(p => p.executableCode);
      const hasCodeExecutionResult = adkEvent.content.parts.some(p => p.codeExecutionResult);

      if (hasExecutableCode) {
        // Show executable code
        const codePart = adkEvent.content.parts.find(p => p.executableCode);
        if (codePart && codePart.executableCode) {
          const code = codePart.executableCode.code || '';
          const language = codePart.executableCode.language || 'unknown';
          const truncated = code.length > 60
            ? code.substring(0, 60).replace(/\n/g, ' ') + '...'
            : code.replace(/\n/g, ' ');
          eventSummary = `Executable Code (${language}): ${truncated}`;
          eventEmoji = '💻';
        }
      }

      if (hasCodeExecutionResult) {
        // Show code execution result
        const resultPart = adkEvent.content.parts.find(p => p.codeExecutionResult);
        if (resultPart && resultPart.codeExecutionResult) {
          const outcome = resultPart.codeExecutionResult.outcome || 'UNKNOWN';
          const output = resultPart.codeExecutionResult.output || '';
          const truncatedOutput = output.length > 60
            ? output.substring(0, 60).replace(/\n/g, ' ') + '...'
            : output.replace(/\n/g, ' ');
          eventSummary = `Code Execution Result (${outcome}): ${truncatedOutput}`;
          eventEmoji = outcome === 'OUTCOME_OK' ? '✅' : '❌';
        }
      }

      if (hasText) {
        // Show text preview in summary
        const textPart = adkEvent.content.parts.find(p => p.text);
        if (textPart && textPart.text) {
          const text = textPart.text;
          const truncated = text.length > 80
            ? text.substring(0, 80) + '...'
            : text;
          eventSummary = `Text: "${truncated}"`;
          eventEmoji = '💭';
        } else {
          eventSummary = 'Text Response';
          eventEmoji = '💭';
        }
      }

      if (hasAudio) {
        // Extract audio info for summary
        const audioPart = adkEvent.content.parts.find(p => p.inlineData);
        if (audioPart && audioPart.inlineData) {
          const mimeType = audioPart.inlineData.mimeType || 'unknown';
          const dataLength = audioPart.inlineData.data ? audioPart.inlineData.data.length : 0;
          // Base64 string length / 4 * 3 gives approximate bytes
          const byteSize = Math.floor(dataLength * 0.75);
          eventSummary = `Audio Response: ${mimeType} (${byteSize.toLocaleString()} bytes)`;
          eventEmoji = '🔊';
        } else {
          eventSummary = 'Audio Response';
          eventEmoji = '🔊';
        }

        // Log audio event with isAudio flag (filtered by checkbox)
        const sanitizedEvent = sanitizeEventForDisplay(adkEvent);
        addConsoleEntry('incoming', eventSummary, sanitizedEvent, eventEmoji, author, true);
      }
    }

    // Create a sanitized version for console display (replace large audio data with summary)
    // Skip if already logged as audio event above
    const isAudioOnlyEvent = adkEvent.content && adkEvent.content.parts &&
      adkEvent.content.parts.some(p => p.inlineData) &&
      !adkEvent.content.parts.some(p => p.text);
    if (!isAudioOnlyEvent) {
      const sanitizedEvent = sanitizeEventForDisplay(adkEvent);
      addConsoleEntry('incoming', eventSummary, sanitizedEvent, eventEmoji, author);
    }

    // Handle turn complete event
    if (adkEvent.turnComplete === true) {
      // Remove typing indicator from current message
      if (currentBubbleElement) {
        const textElement = currentBubbleElement.querySelector(".message-bubble");
        if (textElement) {
          const typingIndicator = textElement.querySelector(".typing-indicator");
          if (typingIndicator) {
            typingIndicator.remove();
          }
        }
      }
      // Remove typing indicator from current output transcription
      if (currentOutputTranscriptionElement) {
        const textElement = currentOutputTranscriptionElement.querySelector(".message-bubble");
        if (textElement) {
          const typingIndicator = textElement.querySelector(".typing-indicator");
          if (typingIndicator) {
            typingIndicator.remove();
          }
        }
      }
      currentMessageId = null;
      currentBubbleElement = null;
      currentOutputTranscriptionId = null;
      currentOutputTranscriptionElement = null;
      inputTranscriptionFinished = false; // Reset for next turn

      // Switch visualizer back to listening state after turn completes
      if (window.updateVoiceState && is_audio) {
        window.updateVoiceState('listening');
      }
      return;
    }

    // Handle interrupted event
    if (adkEvent.interrupted === true) {
      // Stop audio playback if it's playing
      if (audioPlayerNode) {
        audioPlayerNode.port.postMessage({ command: "endOfAudio" });
      }

      // Keep the partial message but mark it as interrupted
      if (currentBubbleElement) {
        const textElement = currentBubbleElement.querySelector(".message-bubble");
        if (textElement) {
          // Remove typing indicator
          const typingIndicator = textElement.querySelector(".typing-indicator");
          if (typingIndicator) {
            typingIndicator.remove();
          }
        }
        // Add interrupted marker
        currentBubbleElement.classList.add("interrupted");
      }

      // Keep the partial output transcription but mark it as interrupted
      if (currentOutputTranscriptionElement) {
        const textElement = currentOutputTranscriptionElement.querySelector(".message-bubble");
        if (textElement) {
          // Remove typing indicator
          const typingIndicator = textElement.querySelector(".typing-indicator");
          if (typingIndicator) {
            typingIndicator.remove();
          }
        }
        // Add interrupted marker
        currentOutputTranscriptionElement.classList.add("interrupted");
      }

      // Reset state so new content creates a new bubble
      currentMessageId = null;
      currentBubbleElement = null;
      currentOutputTranscriptionId = null;
      currentOutputTranscriptionElement = null;
      inputTranscriptionFinished = false; // Reset for next turn
      return;
    }

    // Handle input transcription (user's spoken words)
    if (adkEvent.inputTranscription && adkEvent.inputTranscription.text) {
      const transcriptionText = adkEvent.inputTranscription.text;
      const isFinished = adkEvent.inputTranscription.finished;

      if (transcriptionText) {
        // Ignore late-arriving transcriptions after we've finished for this turn
        if (inputTranscriptionFinished) {
          return;
        }

        if (currentInputTranscriptionId == null) {
          // Create new transcription bubble
          currentInputTranscriptionId = Math.random().toString(36).substring(7);
          // Clean spaces between CJK characters
          const cleanedText = cleanCJKSpaces(transcriptionText);
          currentInputTranscriptionElement = createMessageBubble(cleanedText, true, !isFinished);
          currentInputTranscriptionElement.id = currentInputTranscriptionId;

          // Add a special class to indicate it's a transcription
          currentInputTranscriptionElement.classList.add("transcription");

          messagesDiv.appendChild(currentInputTranscriptionElement);
        } else {
          // Update existing transcription bubble only if model hasn't started responding
          // This prevents late partial transcriptions from overwriting complete ones
          if (currentOutputTranscriptionId == null && currentMessageId == null) {
            if (isFinished) {
              // Final transcription contains the complete text, replace entirely
              const cleanedText = cleanCJKSpaces(transcriptionText);
              updateMessageBubble(currentInputTranscriptionElement, cleanedText, false);
            } else {
              // Partial transcription - append to existing text
              const existingText = currentInputTranscriptionElement.querySelector(".message-bubble").textContent;
              // Remove typing indicator if present
              const cleanText = existingText.replace(/\.\.\.$/, '');
              // Clean spaces between CJK characters before updating
              const accumulatedText = cleanCJKSpaces(cleanText + transcriptionText);
              updateMessageBubble(currentInputTranscriptionElement, accumulatedText, true);
            }
          }
        }

        // If transcription is finished, reset the state and mark as complete
        if (isFinished) {
          currentInputTranscriptionId = null;
          currentInputTranscriptionElement = null;
          inputTranscriptionFinished = true; // Prevent duplicate bubbles from late events
        }

        scrollToBottom();
      }
    }

    // Handle output transcription (model's spoken words)
    if (adkEvent.outputTranscription && adkEvent.outputTranscription.text) {
      const transcriptionText = adkEvent.outputTranscription.text;
      const isFinished = adkEvent.outputTranscription.finished;

      if (transcriptionText) {
        // Finalize any active input transcription when server starts responding
        if (currentInputTranscriptionId != null && currentOutputTranscriptionId == null) {
          // This is the first output transcription - finalize input transcription
          const textElement = currentInputTranscriptionElement?.querySelector(".message-bubble");
          if (textElement) {
            const typingIndicator = textElement.querySelector(".typing-indicator");
            if (typingIndicator) {
              typingIndicator.remove();
            }
          }
          // Reset input transcription state so next user input creates new balloon
          currentInputTranscriptionId = null;
          currentInputTranscriptionElement = null;
          inputTranscriptionFinished = true; // Prevent duplicate bubbles from late events
        }

        if (currentOutputTranscriptionId == null) {
          // Create new transcription bubble for agent
          currentOutputTranscriptionId = Math.random().toString(36).substring(7);
          currentOutputTranscriptionElement = createMessageBubble(transcriptionText, false, !isFinished);
          currentOutputTranscriptionElement.id = currentOutputTranscriptionId;

          // Add a special class to indicate it's a transcription
          currentOutputTranscriptionElement.classList.add("transcription");

          messagesDiv.appendChild(currentOutputTranscriptionElement);
        } else {
          // Update existing transcription bubble
          if (isFinished) {
            // Final transcription contains the complete text, replace entirely
            updateMessageBubble(currentOutputTranscriptionElement, transcriptionText, false);
          } else {
            // Partial transcription - append to existing text
            const existingText = currentOutputTranscriptionElement.querySelector(".message-bubble").textContent;
            // Remove typing indicator if present
            const cleanText = existingText.replace(/\.\.\.$/, '');
            updateMessageBubble(currentOutputTranscriptionElement, cleanText + transcriptionText, true);
          }
        }

        // If transcription is finished, reset the state
        if (isFinished) {
          currentOutputTranscriptionId = null;
          currentOutputTranscriptionElement = null;
        }

        scrollToBottom();
      }
    }

    // Handle content events (text or audio)
    if (adkEvent.content && adkEvent.content.parts) {
      const parts = adkEvent.content.parts;

      // Finalize any active input transcription when server starts responding with content
      if (currentInputTranscriptionId != null && currentMessageId == null && currentOutputTranscriptionId == null) {
        // This is the first content event - finalize input transcription
        const textElement = currentInputTranscriptionElement?.querySelector(".message-bubble");
        if (textElement) {
          const typingIndicator = textElement.querySelector(".typing-indicator");
          if (typingIndicator) {
            typingIndicator.remove();
          }
        }
        // Reset input transcription state so next user input creates new balloon
        currentInputTranscriptionId = null;
        currentInputTranscriptionElement = null;
        inputTranscriptionFinished = true; // Prevent duplicate bubbles from late events
      }

      for (const part of parts) {
        // Handle inline data (audio)
        if (part.inlineData) {
          const mimeType = part.inlineData.mimeType;
          const data = part.inlineData.data;

          if (mimeType && mimeType.startsWith("audio/pcm")) {
            if (audioPlayerNode) {
              console.log("[AUDIO] Playing audio chunk:", data.length, "bytes");
              audioPlayerNode.port.postMessage(base64ToArray(data));
              // Update visualizer to speaking state when playing audio
              if (window.updateVoiceState && is_audio) {
                window.updateVoiceState('speaking');
              }
            } else {
              console.warn("[AUDIO] Audio player not initialized - click 'Start Voice' first");
            }
          }
        }

        // Handle text
        if (part.text) {
          // Add a new message bubble for a new turn
          if (currentMessageId == null) {
            currentMessageId = Math.random().toString(36).substring(7);
            currentBubbleElement = createMessageBubble(part.text, false, true);
            currentBubbleElement.id = currentMessageId;
            messagesDiv.appendChild(currentBubbleElement);
          } else {
            // Update the existing message bubble with accumulated text
            const bubbleEl = currentBubbleElement.querySelector(".message-bubble");
            const existingText = bubbleEl ? bubbleEl.textContent : '';
            // Remove the "..." if present
            const cleanText = existingText.replace(/\s*\.\.\.$/g, '');
            updateMessageBubble(currentBubbleElement, cleanText + part.text, true);
          }

          // Scroll down to the bottom of the messagesDiv
          scrollToBottom();
        }
      }
    }
  };

  // Handle connection close
  websocket.onclose = function (event) {
    console.log("WebSocket connection closed. Code:", event.code, "Reason:", event.reason);
    updateConnectionStatus(false);
    document.getElementById("sendButton").disabled = true;
    addSystemMessage(`Connection closed (code: ${event.code}). Reconnecting in 5 seconds...`);

    // Log to console
    addConsoleEntry('error', 'WebSocket Disconnected', {
      status: 'Connection closed',
      code: event.code,
      reason: event.reason,
      reconnecting: true
    }, '🔌', 'system');

    setTimeout(function () {
      console.log("Reconnecting...");
      addConsoleEntry('outgoing', 'Reconnecting to ADK server...', null, '🔄', 'system');
      connectWebsocket();
    }, 5000);
  };

  websocket.onerror = function (e) {
    console.error("WebSocket error: ", e);
    updateConnectionStatus(false);
    addConsoleEntry('error', 'WebSocket Error', { error: e.type }, '⚠️', 'system');
  };
}
connectWebsocket();

// Add submit handler to the form
function addSubmitHandler() {
  messageForm.onsubmit = function (e) {
    e.preventDefault();
    const message = messageInput.value.trim();

    // Check if there's a pending image
    if (pendingImageData) {
      // Send message with image
      sendMessageWithImage(message, pendingImageData);
      messageInput.value = "";
      return false;
    }

    if (message) {
      // Add user message bubble
      const userBubble = createMessageBubble(message, true, false);
      messagesDiv.appendChild(userBubble);
      scrollToBottom();

      // Clear input
      messageInput.value = "";

      // Send message to server
      sendMessage(message);
      console.log("[CLIENT TO AGENT] " + message);
    }
    return false;
  };
}

// Send a message to the server as JSON
function sendMessage(message) {
  if (websocket && websocket.readyState == WebSocket.OPEN) {
    const jsonMessage = JSON.stringify({
      type: "text",
      text: message
    });
    websocket.send(jsonMessage);

    // Log to console panel
    addConsoleEntry('outgoing', 'User Message: ' + message, null, '💬', 'user');
  }
}

// Decode Base64 data to Array
// Handles both standard base64 and base64url encoding
function base64ToArray(base64) {
  // Convert base64url to standard base64
  // Replace URL-safe characters: - with +, _ with /
  let standardBase64 = base64.replace(/-/g, '+').replace(/_/g, '/');

  // Add padding if needed
  while (standardBase64.length % 4) {
    standardBase64 += '=';
  }

  const binaryString = window.atob(standardBase64);
  const len = binaryString.length;
  const bytes = new Uint8Array(len);
  for (let i = 0; i < len; i++) {
    bytes[i] = binaryString.charCodeAt(i);
  }
  return bytes.buffer;
}

/**
 * Camera handling
 */

const cameraButton = document.getElementById("cameraButton");
const cameraModal = document.getElementById("cameraModal");
const cameraPreview = document.getElementById("cameraPreview");
const closeCameraModal = document.getElementById("closeCameraModal");
const cancelCamera = document.getElementById("cancelCamera");
const captureImageBtn = document.getElementById("captureImage");

let cameraStream = null;

// Open camera modal and start preview
async function openCameraPreview() {
  try {
    // Request access to the user's webcam
    cameraStream = await navigator.mediaDevices.getUserMedia({
      video: {
        width: { ideal: 768 },
        height: { ideal: 768 },
        facingMode: 'user'
      }
    });

    // Set the stream to the video element
    cameraPreview.srcObject = cameraStream;

    // Show the modal
    cameraModal.classList.add('show');

  } catch (error) {
    console.error('Error accessing camera:', error);
    addSystemMessage(`Failed to access camera: ${error.message}`);

    // Log to console
    addConsoleEntry('error', 'Camera access failed', {
      error: error.message,
      name: error.name
    }, '⚠️', 'system');
  }
}

// Close camera modal and stop preview
function closeCameraPreview() {
  // Stop the camera stream
  if (cameraStream) {
    cameraStream.getTracks().forEach(track => track.stop());
    cameraStream = null;
  }

  // Clear the video source
  cameraPreview.srcObject = null;

  // Hide the modal
  cameraModal.classList.remove('show');
}

// Capture image from the live preview
function captureImageFromPreview() {
  if (!cameraStream) {
    addSystemMessage('No camera stream available');
    return;
  }

  try {
    // Create canvas to capture the frame
    const canvas = document.createElement('canvas');
    canvas.width = cameraPreview.videoWidth;
    canvas.height = cameraPreview.videoHeight;
    const context = canvas.getContext('2d');

    // Draw current video frame to canvas
    context.drawImage(cameraPreview, 0, 0, canvas.width, canvas.height);

    // Convert canvas to data URL for display
    const imageDataUrl = canvas.toDataURL('image/jpeg', 0.85);

    // Display the captured image in the chat
    const imageBubble = createImageBubble(imageDataUrl, true);
    messagesDiv.appendChild(imageBubble);
    scrollToBottom();

    // Convert canvas to blob for sending to server
    canvas.toBlob((blob) => {
      // Convert blob to base64 for sending to server
      const reader = new FileReader();
      reader.onloadend = () => {
        const base64data = reader.result.split(',')[1]; // Remove data:image/jpeg;base64, prefix
        sendImage(base64data);
      };
      reader.readAsDataURL(blob);

      // Log to console
      addConsoleEntry('outgoing', `Image captured: ${blob.size} bytes (JPEG)`, {
        size: blob.size,
        type: 'image/jpeg',
        dimensions: `${canvas.width}x${canvas.height}`
      }, '📷', 'user');
    }, 'image/jpeg', 0.85);

    // Close the camera modal
    closeCameraPreview();

  } catch (error) {
    console.error('Error capturing image:', error);
    addSystemMessage(`Failed to capture image: ${error.message}`);

    // Log to console
    addConsoleEntry('error', 'Image capture failed', {
      error: error.message,
      name: error.name
    }, '⚠️', 'system');
  }
}

// Send image to server
function sendImage(base64Image) {
  if (websocket && websocket.readyState === WebSocket.OPEN) {
    const jsonMessage = JSON.stringify({
      type: "image",
      data: base64Image,
      mimeType: "image/jpeg"
    });
    websocket.send(jsonMessage);
    console.log("[CLIENT TO AGENT] Sent image");
  }
}

// Event listeners
cameraButton.addEventListener("click", openCameraPreview);
closeCameraModal.addEventListener("click", closeCameraPreview);
cancelCamera.addEventListener("click", closeCameraPreview);
captureImageBtn.addEventListener("click", captureImageFromPreview);

// Close modal when clicking outside of it
cameraModal.addEventListener("click", (event) => {
  if (event.target === cameraModal) {
    closeCameraPreview();
  }
});

/**
 * Audio handling
 */

let audioPlayerNode;
let audioPlayerContext;
let audioRecorderNode;
let audioRecorderContext;
let micStream;

// Import the audio worklets
import { startAudioPlayerWorklet } from "./audio-player.js";
import { startAudioRecorderWorklet } from "./audio-recorder.js";

// Audio UI elements
const audioVisualizer = document.getElementById("audioVisualizer");
const audioStatus = document.getElementById("audioStatus");
const startAudioButton = document.getElementById("startAudioButton");
const stopAudioButton = document.getElementById("stopAudioButton");

// Start audio
function startAudio() {
  // Start audio output
  startAudioPlayerWorklet().then(([node, ctx]) => {
    audioPlayerNode = node;
    audioPlayerContext = ctx;
  });
  // Start audio input
  startAudioRecorderWorklet(audioRecorderHandler).then(
    ([node, ctx, stream]) => {
      audioRecorderNode = node;
      audioRecorderContext = ctx;
      micStream = stream;
    }
  );
}

// Stop audio
function stopAudio() {
  is_audio = false;

  // Stop microphone stream
  if (micStream) {
    micStream.getTracks().forEach(track => track.stop());
    micStream = null;
  }

  // Close audio contexts
  if (audioRecorderContext) {
    audioRecorderContext.close();
    audioRecorderContext = null;
    audioRecorderNode = null;
  }

  if (audioPlayerContext) {
    audioPlayerContext.close();
    audioPlayerContext = null;
    audioPlayerNode = null;
  }

  // Update UI
  updateVoiceState('idle');
  startAudioButton.classList.remove('hidden');
  startAudioButton.disabled = false;
  stopAudioButton.classList.add('hidden');

  addConsoleEntry('outgoing', 'Audio Mode Disabled', null, '🔇', 'system');
}

// Start the audio only when the user clicked the button
// (due to the gesture requirement for the Web Audio API)
startAudioButton.addEventListener("click", () => {
  startAudioButton.classList.add('hidden');
  stopAudioButton.classList.remove('hidden');
  startAudio();
  is_audio = true;
  updateVoiceState('listening');
  addConsoleEntry('outgoing', 'Audio Mode Enabled', null, '🎤', 'system');
});

// Stop audio button handler
stopAudioButton.addEventListener("click", () => {
  stopAudio();
  stopAudioButton.classList.add('hidden');
  startAudioButton.classList.remove('hidden');
  is_audio = false;
  updateVoiceState('idle');
  addConsoleEntry('outgoing', 'Audio Mode Disabled', null, '🔇', 'system');
});

// Audio recorder handler
function audioRecorderHandler(pcmData) {
  if (websocket && websocket.readyState === WebSocket.OPEN && is_audio) {
    // Send audio as binary WebSocket frame (more efficient than base64 JSON)
    websocket.send(pcmData);
    console.log("[CLIENT TO AGENT] Sent audio chunk: %s bytes", pcmData.byteLength);
  }
}

// Export function to update visualizer from outside (for playback detection)
window.updateVoiceState = updateVoiceState;

// ============================================
// Image Upload Handling
// ============================================

const imageUpload = document.getElementById("imageUpload");
const imagePreviewContainer = document.getElementById("imagePreviewContainer");
const imagePreview = document.getElementById("imagePreview");
const imageFileName = document.getElementById("imageFileName");
const removeImageBtn = document.getElementById("removeImage");

let pendingImageData = null; // Store base64 image data

// Handle image file selection
imageUpload.addEventListener("change", (event) => {
  const file = event.target.files[0];
  if (!file) return;

  // Validate file type
  if (!file.type.startsWith("image/")) {
    alert("Please select an image file.");
    return;
  }

  // Validate file size (max 10MB)
  if (file.size > 10 * 1024 * 1024) {
    alert("Image file is too large. Maximum size is 10MB.");
    return;
  }

  // Read and preview the image
  const reader = new FileReader();
  reader.onload = (e) => {
    const base64Data = e.target.result;
    pendingImageData = base64Data;

    // Show preview
    imagePreview.src = base64Data;
    imageFileName.textContent = file.name;
    imagePreviewContainer.classList.remove("hidden");

    // Update placeholder text
    messageInput.placeholder = "Describe what you want to analyze in this image...";

    addConsoleEntry('outgoing', 'Image Selected', {
      fileName: file.name,
      fileSize: `${(file.size / 1024).toFixed(1)} KB`,
      fileType: file.type
    }, '📤', 'system');
  };
  reader.readAsDataURL(file);
});

// Remove selected image
removeImageBtn.addEventListener("click", () => {
  clearPendingImage();
});

function clearPendingImage() {
  pendingImageData = null;
  imageUpload.value = "";
  imagePreviewContainer.classList.add("hidden");
  imagePreview.src = "";
  imageFileName.textContent = "";
  messageInput.placeholder = "Type your message here...";
}

// Modify the message sending to include image
function sendMessageWithImage(text, imageBase64) {
  if (!websocket || websocket.readyState !== WebSocket.OPEN) {
    console.error("WebSocket not connected");
    return;
  }

  // Create message with image
  const messageData = {
    text: text || "Analyze this medical image and provide detailed findings.",
    mime_type: "text/plain"
  };

  // If there's an image, include it
  if (imageBase64) {
    messageData.image = imageBase64;
    messageData.image_prompt = text || "Analyze this medical image and provide detailed findings.";
  }

  // Log message size
  const jsonStr = JSON.stringify(messageData);
  console.log(`[IMAGE] Sending message: ${jsonStr.length} bytes (${(jsonStr.length / 1024 / 1024).toFixed(2)} MB)`);

  // Send as JSON
  try {
    websocket.send(jsonStr);
    console.log("[IMAGE] Message sent successfully");
  } catch (err) {
    console.error("[IMAGE] Failed to send message:", err);
    addSystemMessage("Failed to send image: " + err.message);
    return;
  }

  // Add to chat UI with new structure
  const userMessageDiv = document.createElement("div");
  userMessageDiv.className = "message user";

  userMessageDiv.innerHTML = `
    <div class="message-avatar user">
      <i class="bi bi-person-fill"></i>
    </div>
    <div class="message-content">
      ${imageBase64 ? `<img src="${imageBase64}" class="message-image" alt="Uploaded image" />` : ''}
      <div class="message-bubble">${text || "Analyze this image"}</div>
    </div>
  `;

  messagesDiv.appendChild(userMessageDiv);
  messagesDiv.scrollTop = messagesDiv.scrollHeight;

  addConsoleEntry('outgoing', 'Message with Image', { text: text, hasImage: !!imageBase64 }, '📤', 'user');

  // Clear the pending image
  clearPendingImage();
}

// ============================================
// Agent Cards (Bootstrap Commands) Handling
// ============================================

const agentCardsSection = document.getElementById("agentCardsSection");
const agentCardsGrid = document.getElementById("agentCardsGrid");
let activeAgentCard = null;
let currentAgentSession = null;

// Session context storage for patient data
window.patientSessionContext = {
  patientId: null,
  name: null,
  age: null,
  gender: null,
  contactNumber: null,
  email: null,
  address: null,
  medicalHistory: [],
  allergies: [],
  currentMedications: [],
  emergencyContact: null,
  insuranceInfo: null,
  onboardingComplete: false,
  lastUpdated: null
};

// Handle agent card clicks
if (agentCardsGrid) {
  agentCardsGrid.addEventListener("click", (event) => {
    const card = event.target.closest(".agent-card");
    if (!card) return;

    const agentType = card.dataset.agent;
    const command = card.dataset.command;

    // If clicking the same active card, deactivate it
    if (activeAgentCard === card) {
      deactivateAgentCard();
      return;
    }

    // Deactivate previous card if any
    if (activeAgentCard) {
      activeAgentCard.classList.remove("active");
    }

    // Activate new card
    card.classList.add("active");
    activeAgentCard = card;
    currentAgentSession = agentType;

    // Start audio if not already started
    if (!is_audio) {
      startAudioButton.click();
    }

    // Send the bootstrap command
    sendAgentCommand(agentType, command);

    // Log to console
    addConsoleEntry('outgoing', `Agent Activated: ${agentType}`, { command }, '🚀', 'system');
  });
}

// Send agent bootstrap command
function sendAgentCommand(agentType, command) {
  if (!websocket || websocket.readyState !== WebSocket.OPEN) {
    console.error("WebSocket not connected");
    addSystemMessage("Cannot start agent - not connected to server");
    return;
  }

  // Build context-aware command for patient onboarding
  let fullCommand = command;

  if (agentType === 'patient-onboarding') {
    // Include existing session context if available
    if (window.patientSessionContext.name) {
      fullCommand += ` Current patient context: Name: ${window.patientSessionContext.name}`;
      if (window.patientSessionContext.age) fullCommand += `, Age: ${window.patientSessionContext.age}`;
      if (window.patientSessionContext.gender) fullCommand += `, Gender: ${window.patientSessionContext.gender}`;
    }
  } else if (window.patientSessionContext.onboardingComplete) {
    // For other agents, include patient context if onboarding is complete
    fullCommand += ` Patient context available: ${window.patientSessionContext.name}, ${window.patientSessionContext.age} years old, ${window.patientSessionContext.gender}.`;
    if (window.patientSessionContext.medicalHistory.length > 0) {
      fullCommand += ` Medical history: ${window.patientSessionContext.medicalHistory.join(', ')}.`;
    }
    if (window.patientSessionContext.allergies.length > 0) {
      fullCommand += ` Allergies: ${window.patientSessionContext.allergies.join(', ')}.`;
    }
  }

  // Add system message to chat
  const agentNames = {
    'patient-onboarding': 'Patient Onboarding',
    'triage': 'Symptom Triage',
    'doctor': 'Doctor Consultation',
    'lab': 'Lab Results Analysis'
  };

  addSystemMessage(`Starting ${agentNames[agentType] || agentType} agent...`);

  // Send the command via WebSocket
  const jsonMessage = JSON.stringify({
    type: "text",
    text: fullCommand
  });
  websocket.send(jsonMessage);

  console.log("[AGENT COMMAND] " + fullCommand);
}

// Deactivate current agent card
function deactivateAgentCard() {
  if (activeAgentCard) {
    activeAgentCard.classList.remove("active");
    activeAgentCard = null;
    currentAgentSession = null;
    addConsoleEntry('outgoing', 'Agent Deactivated', null, '⏹️', 'system');
  }
}

// Update patient session context (called from agent responses)
window.updatePatientSessionContext = function (data) {
  if (data.patientId) window.patientSessionContext.patientId = data.patientId;
  if (data.name) window.patientSessionContext.name = data.name;
  if (data.age) window.patientSessionContext.age = data.age;
  if (data.gender) window.patientSessionContext.gender = data.gender;
  if (data.contactNumber) window.patientSessionContext.contactNumber = data.contactNumber;
  if (data.email) window.patientSessionContext.email = data.email;
  if (data.address) window.patientSessionContext.address = data.address;
  if (data.medicalHistory) window.patientSessionContext.medicalHistory = data.medicalHistory;
  if (data.allergies) window.patientSessionContext.allergies = data.allergies;
  if (data.currentMedications) window.patientSessionContext.currentMedications = data.currentMedications;
  if (data.emergencyContact) window.patientSessionContext.emergencyContact = data.emergencyContact;
  if (data.insuranceInfo) window.patientSessionContext.insuranceInfo = data.insuranceInfo;
  if (data.onboardingComplete !== undefined) window.patientSessionContext.onboardingComplete = data.onboardingComplete;

  window.patientSessionContext.lastUpdated = new Date().toISOString();

  // Log the update
  console.log("[SESSION] Patient context updated:", window.patientSessionContext);
  addConsoleEntry('incoming', 'Patient Session Updated', window.patientSessionContext, '📋', 'system');
};

// Get current patient session context
window.getPatientSessionContext = function () {
  return window.patientSessionContext;
};

// Clear patient session context
window.clearPatientSessionContext = function () {
  window.patientSessionContext = {
    patientId: null,
    name: null,
    age: null,
    gender: null,
    contactNumber: null,
    email: null,
    address: null,
    medicalHistory: [],
    allergies: [],
    currentMedications: [],
    emergencyContact: null,
    insuranceInfo: null,
    onboardingComplete: false,
    lastUpdated: null
  };
  console.log("[SESSION] Patient context cleared");
  addConsoleEntry('outgoing', 'Patient Session Cleared', null, '🗑️', 'system');
};

