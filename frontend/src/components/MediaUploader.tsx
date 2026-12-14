"use client";

import React, { useRef, useState } from "react";
import { Mic, Square, Upload } from "lucide-react";

interface MediaUploaderProps {
  onImageSelected: (file: File, previewUrl: string) => void;
  onAudioRecorded: (blob: Blob) => void;
  promptText: string;
  onPromptChange: (val: string) => void;
  onSubmit: () => void;
  isStreaming: boolean;
}

export function MediaUploader({
  onImageSelected,
  onAudioRecorded,
  promptText,
  onPromptChange,
  onSubmit,
  isStreaming,
}: MediaUploaderProps) {
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const recorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<BlobPart[]>([]);
  const [recording, setRecording] = useState(false);
  const [seconds, setSeconds] = useState(0);
  const timerRef = useRef<number | null>(null);

  const handleFile = (file: File | undefined) => {
    if (!file) return;
    const url = URL.createObjectURL(file);
    onImageSelected(file, url);
  };

  const toggleRecording = async () => {
    if (recording) {
      recorderRef.current?.stop();
      setRecording(false);
      if (timerRef.current) {
        window.clearInterval(timerRef.current);
        timerRef.current = null;
      }
      return;
    }

    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    const mimeType = MediaRecorder.isTypeSupported("audio/webm;codecs=opus")
      ? "audio/webm;codecs=opus"
      : "audio/webm";
    const recorder = new MediaRecorder(stream, { mimeType });
    chunksRef.current = [];

    recorder.ondataavailable = (ev) => {
      if (ev.data.size > 0) chunksRef.current.push(ev.data);
    };
    recorder.onstop = () => {
      const blob = new Blob(chunksRef.current, { type: mimeType });
      onAudioRecorded(blob);
      stream.getTracks().forEach((t) => t.stop());
    };

    recorder.start();
    recorderRef.current = recorder;
    setSeconds(0);
    setRecording(true);
    timerRef.current = window.setInterval(() => {
      setSeconds((s) => s + 1);
    }, 1000);
  };

  return (
    <div className="rounded-lg border border-slate-800 bg-slate-900 p-4 space-y-3">
      <div
        onClick={() => fileInputRef.current?.click()}
        className="flex cursor-pointer flex-col items-center justify-center rounded-md border border-dashed border-slate-700 p-5 text-center hover:border-emerald-400"
      >
        <Upload className="h-6 w-6 text-emerald-400 mb-2" />
        <p className="text-sm text-slate-200">Drop or click to upload PNG / JPEG image</p>
        <input
          ref={fileInputRef}
          type="file"
          accept="image/png,image/jpeg"
          className="hidden"
          onChange={(e) => handleFile(e.target.files?.[0])}
        />
      </div>

      <input
        type="text"
        value={promptText}
        onChange={(e) => onPromptChange(e.target.value)}
        placeholder="Ask about visual regions, defects, or anomalies..."
        className="w-full rounded-md border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100"
      />

      <div className="flex items-center justify-between gap-2">
        <button
          type="button"
          onClick={toggleRecording}
          className="flex items-center gap-2 rounded-md border border-slate-700 bg-slate-800 px-3 py-2 text-xs text-slate-100 hover:bg-slate-700"
        >
          {recording ? <Square className="h-4 w-4 text-rose-400" /> : <Mic className="h-4 w-4 text-emerald-400" />}
          <span>{recording ? `Stop (${seconds}s)` : "Record Voice Query"}</span>
        </button>

        <button
          type="button"
          disabled={isStreaming}
          onClick={onSubmit}
          className="rounded-md bg-emerald-500 px-4 py-2 text-xs font-semibold text-slate-950 hover:bg-emerald-400 disabled:opacity-50"
        >
          {isStreaming ? "Streaming..." : "Run Grounding"}
        </button>
      </div>
    </div>
  );
}
