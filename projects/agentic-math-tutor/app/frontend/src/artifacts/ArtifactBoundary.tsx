// Error boundary around artifact rendering (AC-20.4, AC-20.5). A render error swaps the artifact for a text description of
// the task; the chat goes on. Nothing of the error (message, stack, params) is shown or kept: only the template id and a
// fixed reason code are logged, in memory for the session and to the server (minors-privacy rules 1, 3, 6).
import { Component } from "react";
import type { ReactNode } from "react";
import { MathText } from "../components/MathText";
import { dirOf } from "../rendering/language";
import type { Lang } from "../rendering/language";
import type { ArtifactPayload } from "../api";
import { describeArtifact } from "./fallbackText";
import { maybeInjectFault } from "./fault";
import { reportArtifactFailed } from "./failureLog";

interface Props {
  payload: ArtifactPayload;
  lang: Lang;
  /** Tells the server (best effort) so the teacher view can show the row; receives no error detail. */
  onFailed?: (artifactId: string) => void;
  children: ReactNode;
}

function Probe({ templateId }: { templateId: string }) {
  maybeInjectFault(templateId);
  return null;
}

export function ArtifactFallback({ payload, lang }: { payload: ArtifactPayload; lang: Lang }) {
  const dir = dirOf(lang);
  const d = describeArtifact(payload, lang);
  return (
    <div className="bubble tutor artifact-fallback" lang={lang} dir={dir} data-testid="artifact-fallback">
      <MathText text={d.lead} dir={dir} className="math-text" />
      <MathText text={d.body} dir={dir} className="math-text" />
      {d.options.length > 0 && (
        <ul className="fallback-options">
          {d.options.map((o, i) => (
            <li key={i}>
              <MathText text={o} dir={dir} className="math-text" />
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

export class ArtifactBoundary extends Component<Props, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true }; // the error object is dropped on purpose
  }
  componentDidCatch() {
    const { payload, onFailed } = this.props;
    reportArtifactFailed(payload.template_id);
    try {
      onFailed?.(payload.artifact_id);
    } catch {
      /* best effort: the fallback is already on screen */
    }
  }
  render() {
    const { payload, lang, children } = this.props;
    if (this.state.failed) return <ArtifactFallback payload={payload} lang={lang} />;
    return (
      <>
        <Probe templateId={payload.template_id} />
        {children}
      </>
    );
  }
}
