// artifact_failed events (client side): template id and a fixed reason code only, never content (ADR-0007, minors-privacy
// rule 6). Held in memory for the session; nothing goes to the console or storage.
export interface ArtifactFailedEvent {
  type: "artifact_failed";
  template_id: string;
  reason_code: "render_error";
}

const events: ArtifactFailedEvent[] = [];

export function reportArtifactFailed(templateId: string): void {
  events.push({ type: "artifact_failed", template_id: templateId, reason_code: "render_error" });
}
export function artifactFailedEvents(): readonly ArtifactFailedEvent[] {
  return events;
}
export function clearArtifactFailedEvents(): void {
  events.length = 0;
}
