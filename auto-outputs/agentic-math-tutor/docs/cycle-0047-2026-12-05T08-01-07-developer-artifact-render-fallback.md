# Developer turn, cycle 47

D-G44-04 (AC-20.4) implemented: ArtifactBoundary error boundary with text-description fallback for all five templates (he RTL and en LTR), injected-fault helper (dev/test builds only), in-memory failure log (template id and reason code only), new route POST /sessions/{sid}/artifacts/{aid}/render-failed, teacher view shows a "failed to render" row.
- Five new fallback strings, verified:false.
- make check green: backend 821, frontend 593, QA suites 722.
- Edited QA-owned privacy test whitelist (render_failed field): QA to confirm.
- Fallback wording for non-quiz templates is generic (payload lacks problem statement); injected fault not available in production build.
