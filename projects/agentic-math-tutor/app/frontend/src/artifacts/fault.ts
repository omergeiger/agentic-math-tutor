// Injected render fault for tests and the demo rehearsal (AC-20.4). Off unless set; compiled out of production builds,
// so a student can never trigger it. The fault is a template id (or "*" for all) that makes that template's render throw.
let fault: string | null = null;

export function setArtifactFault(templateId: string | null): void {
  fault = templateId;
}

/** Throws when a fault is injected for this template; called while rendering, inside the error boundary. */
export function maybeInjectFault(templateId: string): void {
  if (import.meta.env.PROD) return;
  const g = (globalThis as { __AMT_ARTIFACT_FAULT__?: unknown }).__AMT_ARTIFACT_FAULT__;
  const active = fault ?? (typeof g === "string" ? g : null);
  if (active === "*" || active === templateId) throw new Error("injected artifact fault");
}
