"use client";

import React, { useEffect, useRef, useState } from "react";
import { GroundedBoxPayload, projectNormalizedBoxToContainer } from "@/lib/sse_client";

interface GroundingCanvasProps {
  imageUrl: string | null;
  boxes: GroundedBoxPayload[];
  showBoxes: boolean;
}

export function GroundingCanvas({ imageUrl, boxes, showBoxes }: GroundingCanvasProps) {
  const containerRef = useRef<HTMLDivElement null |>(null);
  const [size, setSize] = useState<{ width: number; height: number }>({ width: 640, height: 420 });
  const [hoveredIdx, setHoveredIdx] = useState<number | null>(null);

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;

    const update = () => {
      setSize({
        width: el.clientWidth || 640,
        height: el.clientHeight || 420,
      });
    };
    update();

    const observer = new ResizeObserver(update);
    observer.observe(el);
    return () => observer.disconnect();
  }, []);

  if (!imageUrl) {
    return (
      <div className="flex h-80 items-center justify-center rounded-lg border border-slate-800 bg-slate-900 text-sm text-slate-400">
        Upload an image to inspect real-time visual grounding coordinates.
      </div>
    );
  }

  return (
    <div ref={containerRef} className="relative overflow-hidden rounded-lg border border-slate-800 bg-slate-950">
      <img src={imageUrl} alt="Uploaded grounding target" className="block w-full h-auto object-contain" />
      {showBoxes && (
        <svg
          width={size.width}
          height={size.height}
          viewBox={`0 0 ${size.width} ${size.height}`}
          className="pointer-events-none absolute inset-0 h-full w-full"
        >
          {boxes.map((box, idx) => {
            const [x1, y1, x2, y2] = projectNormalizedBoxToContainer(box.box_2d, size.width, size.height);
            const stroke =
              box.severity === "HIGH" ? "#f43f5e" : box.severity === "MED" ? "#f59e0b" : "#10b981";
            return (
              <g
                key={`${box.label}-${idx}`}
                className="pointer-events-auto cursor-pointer"
                onMouseEnter={() => setHoveredIdx(idx)}
                onMouseLeave={() => setHoveredIdx(null)}
              >
                <rect
                  x={x1}
                  y={y1}
                  width={Math.max(4, x2 - x1)}
                  height={Math.max(4, y2 - y1)}
                  fill="none"
                  stroke={stroke}
                  strokeWidth={hoveredIdx === idx ? 3 : 2}
                />
                <text
                  x={x1 + 4}
                  y={Math.max(14, y1 + 14)}
                  fill={stroke}
                  fontSize="12"
                  fontWeight="600"
                >
                  {box.label} [{box.severity}]
                </text>
              </g>
            );
          })}
        </svg>
      )}
    </div>
  );
}
