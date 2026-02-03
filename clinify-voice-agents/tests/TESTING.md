# Clinify Voice Agents - Test Guide

## Manual Testing Procedure

### Prerequisites
1. Ensure `.env` file is configured with valid API credentials
2. Python 3.10+ installed

### Test Steps

1. **Start the server**
   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```

2. **Open browser** at `http://localhost:8000`

3. **Test Agent Cards**
   - Click on "Patient Onboarding" card
   - Verify audio starts automatically
   - Verify bootstrap command is sent

4. **Test Voice Interaction**
   - Click "Start Voice" button
   - Speak into microphone
   - Verify transcription appears
   - Verify agent responds with audio

5. **Test Text Mode**
   - Type a message in input field
   - Click "Send"
   - Verify response appears

6. **Test Image Upload**
   - Click "Upload" button
   - Select an image
   - Verify preview appears
   - Send with message

### Expected Behavior
- WebSocket connects successfully
- Voice input is transcribed in real-time
- Agent responds with audio and text
- Session context persists across interactions
