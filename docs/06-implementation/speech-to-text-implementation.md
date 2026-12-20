# Speech-to-Text Implementation

## Objective

Enable customers to interact with Kindred through spoken requests using a locally hosted speech recognition system.

## Technology Stack

- Whisper.cpp
- Whisper Tiny model
- Browser MediaDevices API
- Web Audio API
- React and TypeScript
- FastAPI

## Processing Pipeline

1. The customer activates the microphone through the frontend.
2. The browser captures microphone audio.
3. Recorded audio samples are converted into a mono, 16-bit PCM WAV file.
4. The frontend sends the audio file to the backend using a multipart HTTP request.
5. The backend invokes Whisper.cpp to transcribe the recording.
6. The transcription is returned to the frontend and displayed to the customer.

## Backend Implementation

`backend/app/api/routes/voice.py`

Endpoint:

`POST /voice/transcribe`

Whisper.cpp performs speech recognition locally, eliminating the need for paid transcription APIs.

## Frontend Implementation

- `frontend/src/VoiceRecorder.tsx`
- `frontend/src/api/voice.ts`

The voice recorder handles microphone access, audio capture, WAV encoding and communication with the transcription endpoint.

## Model Selection

The Whisper Tiny model was selected to support CPU-based inference within the available hardware constraints.

Larger models may improve transcription accuracy but introduce additional memory requirements and processing latency.

## Testing

Local speech transcription and browser-to-backend audio submission have been successfully tested.

A sample local transcription test produced the expected sentence in approximately 0.91 seconds. This represents an individual test rather than a comprehensive performance benchmark.

## Current Limitations

- Audio is submitted after recording rather than streamed continuously.
- Transcription is not yet connected to the conversational agent.
- Text-to-speech has not yet been implemented.
- Microphone and audio resource cleanup requires further improvement.
- Transcription accuracy under background noise and different accents requires evaluation.

## Future Improvements

- Integration with conversational agent processing
- Streaming speech recognition
- Voice activity detection
- Interruption handling
- Text-to-speech integration
- End-to-end voice latency measurement