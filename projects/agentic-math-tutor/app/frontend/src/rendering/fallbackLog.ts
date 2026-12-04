// render_fallback events carry a reason code and a length only, never content (ADR-0005, minors-privacy rule 6).
// Held in memory for the session; nothing is written to the console, storage or the network.
import type { FallbackReason } from "./katexRender";

export interface RenderFallbackEvent {
  type: "render_fallback";
  reason: FallbackReason;
  length: number;
}

const events: RenderFallbackEvent[] = [];

export function reportRenderFallback(reason: FallbackReason, length: number): void {
  events.push({ type: "render_fallback", reason, length });
}
export function renderFallbackEvents(): readonly RenderFallbackEvent[] {
  return events;
}
export function clearRenderFallbackEvents(): void {
  events.length = 0;
}
