export interface GroundedBoxPayload {
  type: "box";
  label: string;
  box_2d: [number, number, number, number];
  severity: "LOW" | "MED" | "HIGH";
}

export interface TelemetryPayload {
  type: "telemetry";
  transcription_ms: number;
  ttft_ms: number;
  total_ms: number;
  image_width: number;
  image_height: number;
}

export interface StreamHandlers {
  onText: (delta: string) => void;
  onBox: (box: GroundedBoxPayload) => void;
  onTranscript?: (text: string, ms: number) => void;
  onTelemetry?: (telemetry: TelemetryPayload) => void;
}

export function projectNormalizedBoxToContainer(
  box2d: [number, number, number, number],
  containerWidth: number,
  containerHeight: number
): [number, number, number, number] {
  const [ymin, xmin, ymax, xmax] = box2d;
  const x1 = (xmin / 1000) * containerWidth;
  const y1 = (ymin / 1000) * containerHeight;
  const x2 = (xmax / 1000) * containerWidth;
  const y2 = (ymax / 1000) * containerHeight;
  return [x1, y1, x2, y2];
}

export async function streamAnalyzeMultimodal(
  backendUrl: string,
  formData: FormData,
  handlers: StreamHandlers
): Promise<void> {
  const resp = await fetch(`${backendUrl.replace(/\/$/, "")}/api/analyze-stream`, {
    method: "POST",
    body: formData,
  });

  if (!resp.ok || !resp.body) {
    throw new Error(`Stream request failed with status ${resp.status}`);
  }

  const reader = resp.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let currentEvent = "message";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    const lines = buffer.split(/\r?\n/);
    buffer = lines.pop() ?? "";

    for (const line of lines) {
      if (line.startsWith("event:")) {
        currentEvent = line.slice(6).trim();
      } else if (line.startsWith("data:")) {
        const rawData = line.slice(5).trim();
        if (!rawData) continue;
        try {
          const parsed = JSON.parse(rawData);
          if (currentEvent === "text" && typeof parsed.delta === "string") {
            handlers.onText(parsed.delta);
          } else if (currentEvent === "box") {
            handlers.onBox(parsed as GroundedBoxPayload);
          } else if (currentEvent === "transcript" && typeof parsed.text === "string") {
            handlers.onTranscript?.(parsed.text, Number(parsed.transcription_ms || 0));
          } else if (currentEvent === "telemetry") {
            handlers.onTelemetry?.(parsed as TelemetryPayload);
          }
        } catch {
          // Ignore partial or malformed keep-alive fragments
        }
      }
    }
  }
}
