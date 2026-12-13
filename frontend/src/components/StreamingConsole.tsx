"use client";

import React from "react";
import { GroundedBoxPayload, TelemetryPayload } from "@/lib/sse_client";

interface StreamingConsoleProps {
  streamedText: string;
  transcript: string | null;
  boxes: GroundedBoxPayload[];
  telemetry: TelemetryPayload | null;
}

export function StreamingConsole({
  streamedText,
  transcript,
  boxes,
  telemetry,
}: StreamingConsoleProps) {
  return (
    <div className="rounded-lg border border-slate-800 bg-slate-900 p-4 space-y-3">
      <div className="flex flex-wrap gap-3 text-xs text-slate-300 border-b border-slate-800 pb-2">
        <span>Audio MS: <strong>{telemetry ? `${telemetry.transcription_ms}ms` : "--"}</strong></span>
        <span>TTFT: <strong>{telemetry ? `${telemetry.ttft_ms}ms` : "--"}</strong></span>
        <span>Total: <strong>{telemetry ? `${telemetry.total_ms}ms` : "--"}</strong></span>
        <span>Boxes: <strong>{boxes.length}</strong></span>
      </div>

      {transcript && (
        <div className="rounded bg-slate-950 p-2 text-xs text-emerald-300">
          Transcript: {transcript}
        </div>
      )}

      <pre className="max-h-72 overflow-y-auto whitespace-pre-wrap rounded bg-slate-950 p-3 text-xs text-slate-200">
        {streamedText || "Streaming VLM analysis tokens will appear here..."}
      </pre>
    </div>
  );
}
