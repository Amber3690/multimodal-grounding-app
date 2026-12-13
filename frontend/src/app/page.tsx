"use client";

import React, { useState } from "react";
import { GroundingCanvas } from "@/components/GroundingCanvas";
import { MediaUploader } from "@/components/MediaUploader";
import { StreamingConsole } from "@/components/StreamingConsole";
import { GroundedBoxPayload, streamAnalyzeMultimodal, TelemetryPayload } from "@/lib/sse_client";

const BACKEND_URL = process.env.NEXT_PUBLIC_BACKEND_URL || "http://localhost:8000";

export default function HomePage() {
  const [imageFile, setImageFile] = useState<File | null>(null);
  const [imageUrl, setImageUrl] = useState<string | null>(null);
  const [audioBlob, setAudioBlob] = useState<Blob | null>(null);
  const [promptText, setPromptText] = useState<string>(
    "Highlight key structural or UI regions and rate severity."
  );
  const [showBoxes, setShowBoxes] = useState<boolean>(true);
  const [isStreaming, setIsStreaming] = useState<boolean>(false);
  const [streamedText, setStreamedText] = useState<string>("");
  const [transcript, setTranscript] = useState<string | null>(null);
  const [boxes, setBoxes] = useState<GroundedBoxPayload[]>([]);
  const [telemetry, setTelemetry] = useState<TelemetryPayload | null>(null);

  const handleRun = async () => {
    if (!imageFile) return;
    setIsStreaming(true);
    setStreamedText("");
    setTranscript(null);
    setBoxes([]);
    setTelemetry(null);

    const formData = new FormData();
    formData.append("image", imageFile);
    if (promptText.trim()) formData.append("prompt", promptText.trim());
    if (audioBlob) formData.append("audio", audioBlob, "audio.webm");

    try {
      await streamAnalyzeMultimodal(BACKEND_URL, formData, {
        onText: (delta) => setStreamedText((prev) => prev + delta),
        onBox: (box) => setBoxes((prev) => [...prev, box]),
        onTranscript: (text) => setTranscript(text),
        onTelemetry: (t) => setTelemetry(t),
      });
    } finally {
      setIsStreaming(false);
    }
  };

  return (
    <main className="min-h-screen bg-slate-950 text-slate-100 p-6">
      <div className="mx-auto max-w-6xl space-y-5">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-xl font-bold">Multimodal Visual Grounding & SSE Studio</h1>
            <p className="text-xs text-slate-400">FastAPI + Whisper/VLM + SSE + Responsive Canvas</p>
          </div>
          <label className="flex items-center gap-2 text-xs text-slate-300">
            <input
              type="checkbox"
              checked={showBoxes}
              onChange={(e) => setShowBoxes(e.target.checked)}
            />
            Show Bounding Boxes
          </label>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          <div className="space-y-4">
            <MediaUploader
              onImageSelected={(file, url) => {
                setImageFile(file);
                setImageUrl(url);
              }}
              onAudioRecorded={(blob) => setAudioBlob(blob)}
              promptText={promptText}
              onPromptChange={setPromptText}
              onSubmit={handleRun}
              isStreaming={isStreaming}
            />
            <StreamingConsole
              boxes={boxes}
              streamedText={streamedText}
              telemetry={telemetry}
              transcript={transcript}
            />
          </div>
          <GroundingCanvas boxes={boxes} imageUrl={imageUrl} showBoxes={showBoxes} />
        </div>
      </div>
    </main>
  );
}
