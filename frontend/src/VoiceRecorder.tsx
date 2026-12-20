
import { useRef, useState } from "react";
import { transcribeAudio } from "./api/voice";

interface VoiceRecorderProps {
  onTranscription: (text: string) => void;
  disabled?: boolean;
}

export default function VoiceRecorder({
  onTranscription,
  disabled = false,
}: VoiceRecorderProps) {
  const [isRecording, setIsRecording] = useState(false);
  const [isTranscribing, setIsTranscribing] = useState(false);
  const [error, setError] = useState("");

  const audioContextRef = useRef<AudioContext | null>(null);
  const processorRef = useRef<ScriptProcessorNode | null>(null);
  const sourceRef = useRef<MediaStreamAudioSourceNode | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const audioChunksRef = useRef<Float32Array[]>([]);
  const sampleRateRef = useRef(44100);

  async function startRecording() {
    try {
      setError("");

      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
        },
      });

      streamRef.current = stream;

      const audioContext = new AudioContext();
      audioContextRef.current = audioContext;
      sampleRateRef.current = audioContext.sampleRate;

      const source = audioContext.createMediaStreamSource(stream);
      sourceRef.current = source;

      const processor = audioContext.createScriptProcessor(4096, 1, 1);
      processorRef.current = processor;

      audioChunksRef.current = [];

      processor.onaudioprocess = (event) => {
        const channelData = event.inputBuffer.getChannelData(0);
        audioChunksRef.current.push(new Float32Array(channelData));
      };

      source.connect(processor);
      processor.connect(audioContext.destination);

      setIsRecording(true);
    } catch {
      setError("Microphone access failed. Please check your browser permissions.");
    }
  }

  async function stopRecording() {
    if (!audioContextRef.current || !streamRef.current) return;

    setIsRecording(false);
    setIsTranscribing(true);
    setError("");

    try {
      processorRef.current?.disconnect();
      sourceRef.current?.disconnect();

      streamRef.current.getTracks().forEach((track) => track.stop());

      await audioContextRef.current.close();

      const totalSamples = audioChunksRef.current.reduce(
        (total, chunk) => total + chunk.length,
        0,
      );

      const samples = new Float32Array(totalSamples);
      let offset = 0;

      for (const chunk of audioChunksRef.current) {
        samples.set(chunk, offset);
        offset += chunk.length;
      }

      const wavBlob = createWavBlob(samples, sampleRateRef.current);
      const result = await transcribeAudio(wavBlob);

      if (result.text.trim()) {
        onTranscription(result.text.trim());
      } else {
        setError("I couldn't hear anything clearly. Please try again.");
      }
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Transcription failed. Please try again.",
      );
    } finally {
      audioContextRef.current = null;
      processorRef.current = null;
      sourceRef.current = null;
      streamRef.current = null;
      audioChunksRef.current = [];
      setIsTranscribing(false);
    }
  }

  function createWavBlob(samples: Float32Array, sampleRate: number): Blob {
    const bytesPerSample = 2;
    const buffer = new ArrayBuffer(44 + samples.length * bytesPerSample);
    const view = new DataView(buffer);

    function writeString(offset: number, value: string) {
      for (let i = 0; i < value.length; i++) {
        view.setUint8(offset + i, value.charCodeAt(i));
      }
    }

    writeString(0, "RIFF");
    view.setUint32(4, 36 + samples.length * bytesPerSample, true);
    writeString(8, "WAVE");
    writeString(12, "fmt ");
    view.setUint32(16, 16, true);
    view.setUint16(20, 1, true);
    view.setUint16(22, 1, true);
    view.setUint32(24, sampleRate, true);
    view.setUint32(28, sampleRate * bytesPerSample, true);
    view.setUint16(32, bytesPerSample, true);
    view.setUint16(34, 16, true);
    writeString(36, "data");
    view.setUint32(40, samples.length * bytesPerSample, true);

    let position = 44;

    for (let i = 0; i < samples.length; i++) {
      const sample = Math.max(-1, Math.min(1, samples[i]));
      const pcmValue = sample < 0 ? sample * 0x8000 : sample * 0x7fff;

      view.setInt16(position, pcmValue, true);
      position += bytesPerSample;
    }

    return new Blob([buffer], { type: "audio/wav" });
  }

  return (
    <div className="voice-recorder">
      <button
        type="button"
        onClick={isRecording ? stopRecording : startRecording}
        disabled={isTranscribing || (disabled && !isRecording)}
      >
        {isRecording
          ? "Stop recording"
          : isTranscribing
            ? "Transcribing..."
            : "Start speaking"}
      </button>

      {error && <p role="alert">{error}</p>}
    </div>
  );
}
