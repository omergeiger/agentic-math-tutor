// number-line (docs/artifacts/number-line.md, slice 12): modes mark_solution and show_solution. The line, ticks, handle and ray
// live in a dir="ltr" canvas in both languages (smaller values always on the left, never mirrored); captions and controls are
// HTML outside it, from the string table. The payload carries no solution; the answer {boundary, closed, direction} goes to the
// server once per "Check" and only a neutral verdict comes back. Marks live in component state only (no storage).
import { useId, useRef, useState } from "react";
import { t, term } from "../i18n";
import type { StringKey } from "../i18n";
import { dirOf } from "../rendering/language";
import type { Lang } from "../rendering/language";

export type Direction = "smaller" | "larger";
export interface NumberLinePayload {
  artifact_id: string;
  template_id: "number-line";
  schema_version: string;
  mode: "mark_solution" | "show_solution";
  range: [number, number];
  step: number;
  variable: string;
  shown?: { boundary: number; closed: boolean; direction: Direction };
}
export type NumberLineResult = "correct" | "partial" | "incorrect";
export type NumberLineSubmission =
  | { artifact_id: string; kind: "answer_submitted"; boundary: number; closed: boolean; direction: Direction }
  | { artifact_id: string; kind: "reset" };

const isNum = (v: unknown): v is number => typeof v === "number" && Number.isFinite(v);

/** Defense in depth (ADR-0007): the same bounds as number-line.schema.json for the fields the client reads. */
export function isNumberLinePayload(p: unknown): p is NumberLinePayload {
  if (typeof p !== "object" || p === null) return false;
  const q = p as Record<string, unknown>;
  if (q.template_id !== "number-line" || q.schema_version !== "0.1") return false;
  if (typeof q.artifact_id !== "string" || !["mark_solution", "show_solution"].includes(String(q.mode)))
    return false;
  const r = q.range;
  if (!Array.isArray(r) || r.length !== 2 || !isNum(r[0]) || !isNum(r[1]) || r[0] >= r[1]) return false;
  if (r[0] < -100 || r[1] > 100 || !isNum(q.step) || q.step <= 0) return false;
  if (typeof q.variable !== "string" || !/^[a-z]$/.test(q.variable)) return false;
  if (q.mode === "show_solution") {
    const s = q.shown as Record<string, unknown> | undefined;
    return (
      !!s &&
      isNum(s.boundary) &&
      typeof s.closed === "boolean" &&
      (s.direction === "smaller" || s.direction === "larger")
    );
  }
  return q.shown === undefined;
}

/** A number with a true minus sign (U+2212), as the tick labels and the slider text show it. */
export const fmt = (n: number): string => String(n).replace("-", "−");

const W = 640;
const PAD = 32;
const Y = 56;
const MAX_LABELS = 25;
// D-S12-02: the handle bar stops above the tick-label row (labels are at Y + 24, 14 px high), so the boundary label stays readable.
const HANDLE_H = 32;

interface Props {
  payload: NumberLinePayload;
  lang: Lang;
  /** Sends one committed answer (or a reset) to the server; resolves with the verdict. */
  onSubmit: (s: NumberLineSubmission) => Promise<NumberLineResult>;
}

export function NumberLine({ payload, lang, onSubmit }: Props) {
  const dir = dirOf(lang);
  const L = (k: StringKey, p: Record<string, string> = {}) => t(k, lang, p);
  const uid = useId();
  const [lo, hi] = payload.range;
  const step = payload.step;
  const count = Math.round((hi - lo) / step);
  const ticks = Array.from({ length: count + 1 }, (_, i) => lo + i * step);
  const every = Math.ceil((count + 1) / MAX_LABELS);
  const xOf = (v: number) => PAD + ((v - lo) / (hi - lo)) * (W - 2 * PAD);
  const snap = (v: number) => Math.min(hi, Math.max(lo, lo + Math.round((v - lo) / step) * step));

  const acts = payload.mode === "mark_solution";
  const [boundary, setBoundary] = useState<number>(snap((lo + hi) / 2));
  const [placed, setPlaced] = useState(false);
  const [closed, setClosed] = useState(false);
  const [direction, setDirection] = useState<Direction | null>(null);
  const [verdict, setVerdict] = useState<NumberLineResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);
  const svgRef = useRef<SVGSVGElement>(null);
  const dragging = useRef(false);
  const locked = verdict === "correct" || busy;

  const edit = (apply: () => void) => {
    if (locked) return;
    apply();
    setVerdict(null);
  };
  const move = (v: number) =>
    edit(() => {
      setBoundary(snap(v));
      setPlaced(true);
    });
  const fromPointer = (clientX: number) => {
    const box = svgRef.current?.getBoundingClientRect();
    if (!box || box.width === 0) return;
    const x = ((clientX - box.left) / box.width) * W;
    move(lo + ((x - PAD) / (W - 2 * PAD)) * (hi - lo));
  };
  const onKey = (e: React.KeyboardEvent) => {
    // Keys act on values, not on screen sides: increase = right/up (the canvas is LTR in both languages).
    const delta: Record<string, number> = {
      ArrowRight: step,
      ArrowUp: step,
      ArrowLeft: -step,
      ArrowDown: -step,
    };
    if (e.key in delta) move(boundary + delta[e.key]!);
    else if (e.key === "Home") move(lo);
    else if (e.key === "End") move(hi);
    else return;
    e.preventDefault();
  };

  const check = async () => {
    if (!placed || direction === null || locked) return;
    setBusy(true);
    setFailed(false);
    try {
      setVerdict(
        await onSubmit({
          artifact_id: payload.artifact_id,
          kind: "answer_submitted",
          boundary,
          closed,
          direction,
        }),
      );
    } catch {
      setFailed(true); // nothing is lost: the marks stay
    } finally {
      setBusy(false);
    }
  };
  const reset = () => {
    if (busy) return;
    const had = placed || direction !== null || verdict !== null;
    setBoundary(snap((lo + hi) / 2));
    setPlaced(false);
    setClosed(false);
    setDirection(null);
    setVerdict(null);
    setFailed(false);
    if (had) void onSubmit({ artifact_id: payload.artifact_id, kind: "reset" }).catch(() => undefined);
  };

  const shown = payload.shown;
  const rayOf = (b: number, d: Direction) => {
    const x1 = xOf(b);
    const x2 = d === "larger" ? W - PAD / 2 : PAD / 2;
    return { x1, x2, tip: d === "larger" ? [x2, x2 - 9, x2 - 9] : [x2, x2 + 9, x2 + 9] };
  };
  const showRay = shown
    ? rayOf(shown.boundary, shown.direction)
    : placed && direction
      ? rayOf(boundary, direction)
      : null;
  const dot = shown ? { v: shown.boundary, closed: shown.closed } : placed ? { v: boundary, closed } : null;
  const stateWord = term(closed ? "closed-circle" : "open-circle", lang);
  const feedback =
    verdict === "correct"
      ? L("nl.feedbackCorrect")
      : verdict === "partial"
        ? L("nl.feedbackPartial")
        : verdict === "incorrect"
          ? L("nl.feedbackIncorrect")
          : "";

  return (
    <figure className="artifact number-line" data-template="number-line" lang={lang} dir={dir}>
      <figcaption className="nl-title">{L("nl.title")}</figcaption>
      <div className="nl-canvas" dir="ltr" data-testid="nl-canvas">
        <svg
          ref={svgRef}
          viewBox={`0 0 ${W} 112`}
          role="img"
          aria-label={shown ? L("nl.rayLabel") : L("nl.title")}
          onPointerDown={(e) => {
            if (!acts || locked) return;
            dragging.current = true;
            e.currentTarget.setPointerCapture?.(e.pointerId);
            fromPointer(e.clientX);
          }}
          onPointerMove={(e) => dragging.current && fromPointer(e.clientX)}
          onPointerUp={() => (dragging.current = false)}
          onPointerCancel={() => (dragging.current = false)}
        >
          <defs>
            <pattern
              id={`${uid}-hatch`}
              width="6"
              height="6"
              patternUnits="userSpaceOnUse"
              patternTransform="rotate(45)"
            >
              <line x1="0" y1="0" x2="0" y2="6" stroke="currentColor" strokeWidth="2" />
            </pattern>
          </defs>
          <line x1={PAD / 2} x2={W - PAD / 2} y1={Y} y2={Y} stroke="currentColor" strokeWidth="2" />
          {ticks.map((v, i) => (
            <g key={v}>
              <line x1={xOf(v)} x2={xOf(v)} y1={Y - 6} y2={Y + 6} stroke="currentColor" strokeWidth="1.5" />
              {i % every === 0 && (
                <text
                  x={xOf(v)}
                  y={Y + 24}
                  textAnchor="middle"
                  fontSize="14"
                  fill="currentColor"
                  data-tick={v}
                >
                  {fmt(v)}
                </text>
              )}
            </g>
          ))}
          {showRay && (
            <g data-testid="nl-ray" aria-hidden="true">
              <rect
                x={Math.min(showRay.x1, showRay.x2)}
                y={Y - 8}
                width={Math.abs(showRay.x2 - showRay.x1)}
                height="16"
                fill={`url(#${uid}-hatch)`}
                opacity="0.55"
              />
              <line x1={showRay.x1} x2={showRay.x2} y1={Y} y2={Y} stroke="currentColor" strokeWidth="6" />
              <polygon
                points={`${showRay.tip[0]},${Y} ${showRay.tip[1]},${Y - 7} ${showRay.tip[2]},${Y + 7}`}
                fill="currentColor"
              />
            </g>
          )}
          {dot && (
            <circle
              cx={xOf(dot.v)}
              cy={Y}
              r="9"
              stroke="currentColor"
              strokeWidth="3"
              fill={dot.closed ? "currentColor" : "var(--surface, #fff)"}
              data-testid="nl-dot"
              data-closed={dot.closed ? "true" : "false"}
            />
          )}
          {acts && (
            <g
              role="slider"
              tabIndex={0}
              aria-label={L("nl.title")}
              aria-valuemin={lo}
              aria-valuemax={hi}
              aria-valuenow={boundary}
              aria-valuetext={L("nl.handleValueText", { n: fmt(boundary), state: stateWord })}
              aria-disabled={locked}
              onKeyDown={onKey}
              className="nl-handle"
              data-testid="nl-handle"
            >
              <circle cx={xOf(boundary)} cy={Y} r="22" fill="transparent" />
              <rect
                x={xOf(boundary) - 3}
                y={Y - 22}
                width="6"
                height={HANDLE_H}
                fill="currentColor"
                opacity={placed ? 0.9 : 0.35}
                strokeDasharray={placed ? undefined : "4 3"}
              />
            </g>
          )}
        </svg>
      </div>
      {shown && <p className="nl-caption">{L("nl.rayLabel")}</p>}
      {acts && (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            void check();
          }}
        >
          <div className="nl-row" role="group" aria-label={L("nl.title")}>
            <button
              type="button"
              className="nl-toggle"
              aria-pressed={!closed}
              disabled={locked}
              onClick={() => edit(() => setClosed(false))}
              data-testid="nl-open"
            >
              <span aria-hidden="true">○ </span>
              {L("nl.openToggle")}
            </button>
            <button
              type="button"
              className="nl-toggle"
              aria-pressed={closed}
              disabled={locked}
              onClick={() => edit(() => setClosed(true))}
              data-testid="nl-closed"
            >
              <span aria-hidden="true">● </span>
              {L("nl.closedToggle")}
            </button>
          </div>
          <div className="nl-row" role="radiogroup" aria-label={L("nl.rayLabel")}>
            {(["smaller", "larger"] as const).map((d) => (
              <label key={d} className="nl-dir">
                <input
                  type="radio"
                  name={`${uid}-dir`}
                  checked={direction === d}
                  disabled={locked}
                  onChange={() => edit(() => setDirection(d))}
                  data-testid={`nl-dir-${d}`}
                />
                <span dir="ltr" aria-hidden="true">
                  {d === "smaller" ? "←" : "→"}{" "}
                </span>
                {L(d === "smaller" ? "nl.dirSmaller" : "nl.dirLarger")}
              </label>
            ))}
          </div>
          <div className="nl-row">
            <button type="submit" className="primary" disabled={!placed || direction === null || locked}>
              {L("nl.check")}
            </button>
            <button type="button" onClick={reset} disabled={busy} data-testid="nl-reset">
              {L("nl.reset")}
            </button>
          </div>
          <p
            role="status"
            aria-live="polite"
            className={`nl-feedback ${verdict ?? ""}`}
            data-testid="nl-feedback"
          >
            {verdict === "correct" ? "✓ " : verdict ? "✗ " : ""}
            {feedback}
          </p>
          {failed && (
            <p role="alert" className="banner">
              {L("retry")}
            </p>
          )}
        </form>
      )}
    </figure>
  );
}
