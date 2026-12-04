// MathText (ADR-0005): text runs in the container direction, every math segment an isolated LTR unit.
import { Fragment, memo, useEffect, useMemo } from "react";
import type { ReactNode } from "react";
import { segment } from "../rendering/segmenter";
import { renderMath } from "../rendering/katexRender";
import type { FallbackReason } from "../rendering/katexRender";
import { reportRenderFallback } from "../rendering/fallbackLog";
import type { Dir } from "../rendering/language";

// Latin runs of two or more letters that are not math (Pythagoras, MC-neg-bigger-is-greater) stay LTR inside RTL text.
const LATIN_RUN = /[A-Za-z]{2,}[A-Za-z0-9]*(?:[-_][A-Za-z0-9]+)*/g;

export function wrapLatinRuns(text: string, dir: Dir): ReactNode[] {
  if (dir !== "rtl") return [text];
  const out: ReactNode[] = [];
  let last = 0;
  for (const m of text.matchAll(LATIN_RUN)) {
    const at = m.index ?? 0;
    if (at > last) out.push(text.slice(last, at));
    out.push(
      <bdi key={at} dir="ltr">
        {m[0]}
      </bdi>,
    );
    last = at + m[0].length;
  }
  if (last < text.length) out.push(text.slice(last));
  return out;
}

const ISOLATE_STYLE = { unicodeBidi: "isolate", whiteSpace: "nowrap" } as const;

interface Props {
  text: string;
  dir: Dir;
  className?: string;
}

function MathTextInner({ text, dir, className }: Props) {
  const { nodes, fallbacks } = useMemo(() => {
    const fb: { reason: FallbackReason; length: number }[] = [];
    const out: ReactNode[] = [];
    segment(text).forEach((s, i) => {
      if (s.kind === "text") {
        out.push(<Fragment key={i}>{wrapLatinRuns(s.text, dir)}</Fragment>);
      } else if (s.kind === "open") {
        // streaming: an unclosed span is shown as plain code until the closing `$` arrives
        out.push(
          <code key={i} dir="ltr" className="math-open">
            {s.raw}
          </code>,
        );
      } else {
        const r = renderMath(s.tex, s.display);
        if (r.ok) {
          out.push(
            s.display ? (
              <div
                key={i}
                className="math-display"
                dir="ltr"
                style={{ unicodeBidi: "isolate", overflowX: "auto" }}
                dangerouslySetInnerHTML={{ __html: r.html }}
              />
            ) : (
              <span
                key={i}
                className="math"
                dir="ltr"
                style={ISOLATE_STYLE}
                dangerouslySetInnerHTML={{ __html: r.html }}
              />
            ),
          );
        } else {
          fb.push({ reason: r.reason, length: s.tex.length });
          out.push(
            <code key={i} dir="ltr" className="math-fallback" data-reason={r.reason}>
              {s.tex}
            </code>,
          );
        }
      }
    });
    return { nodes: out, fallbacks: fb };
  }, [text, dir]);

  useEffect(() => {
    for (const f of fallbacks) reportRenderFallback(f.reason, f.length);
  }, [fallbacks]);

  return <span className={className}>{nodes}</span>;
}

export const MathText = memo(MathTextInner);
