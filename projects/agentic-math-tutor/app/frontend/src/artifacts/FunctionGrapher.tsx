// function-grapher (docs/artifacts/function-grapher.md, slice 13): modes build_line, fit_line, find_intersection (handles or a
// marker, one Check), read_slope_intercept, model_situation, investigate (a marker, no Check: the answer is typed in the chat)
// and show_solution. The grid, lines and handles live in a dir="ltr" SVG in both languages (x grows to the right, y upward,
// never mirrored); axis names, captions and controls are HTML outside it, from the string table. The payload is geometry only;
// the answer {handles} or {point} goes to the server once per "Check" and only a neutral verdict comes back. Positions live in
// component state only (no storage, no logging).
import { useId, useRef, useState } from "react";
import { MathText } from "../components/MathText";
import { t } from "../i18n";
import type { StringKey } from "../i18n";
import { dirOf } from "../rendering/language";
import type { Lang } from "../rendering/language";

export type GrapherMode =
  | "build_line"
  | "fit_line"
  | "find_intersection"
  | "read_slope_intercept"
  | "model_situation"
  | "investigate"
  | "show_solution";
export interface Seg {
  id: string;
  x1: number;
  y1: number;
  x2: number;
  y2: number;
}
export interface SolutionLine extends Seg {
  tex: string;
  axis_points: { axis: "x" | "y"; x: number; y: number }[];
}
export interface FunctionGrapherPayload {
  artifact_id: string;
  template_id: "function-grapher";
  schema_version: string;
  mode: GrapherMode;
  x_range: [number, number];
  y_range: [number, number];
  grid_step: number;
  axis: { x: string; y: string };
  snap?: number;
  points?: { label: string | null; x: number; y: number }[];
  fixed_slope?: number | null;
  handles?: { id: string; x: number; y: number }[];
  marker?: { id: string; x: number; y: number; on_segment: string };
  segments?: Seg[];
  solution?: { lines: SolutionLine[]; point: { x: number; y: number } | null };
}
export type GrapherResult = "correct" | "partial" | "incorrect" | "none" | "reset";
export type GrapherSubmission =
  | { artifact_id: string; kind: "answer_submitted"; handles: [number, number][] }
  | { artifact_id: string; kind: "answer_submitted"; point: [number, number] }
  | { artifact_id: string; kind: "interaction" }
  | { artifact_id: string; kind: "reset" };

const MODES: GrapherMode[] = [
  "build_line",
  "fit_line",
  "find_intersection",
  "read_slope_intercept",
  "model_situation",
  "investigate",
  "show_solution",
];
const isNum = (v: unknown): v is number => typeof v === "number" && Number.isFinite(v);
const isPair = (v: unknown): v is [number, number] => Array.isArray(v) && v.length === 2 && v.every(isNum);
const FORBIDDEN = ["m", "b", "slope", "intercept", "equation", "intersection", "answer"];

const isSeg = (s: unknown): s is Seg => {
  const q = s as Record<string, unknown> | null;
  return !!q && typeof q.id === "string" && ["x1", "y1", "x2", "y2"].every((k) => isNum(q[k]));
};

/** Defense in depth (ADR-0007): the same bounds as function-grapher.schema.json for the fields the client reads. */
export function isFunctionGrapherPayload(p: unknown): p is FunctionGrapherPayload {
  if (typeof p !== "object" || p === null) return false;
  const q = p as Record<string, unknown>;
  if (q.template_id !== "function-grapher" || q.schema_version !== "0.1") return false;
  if (typeof q.artifact_id !== "string" || !MODES.includes(q.mode as GrapherMode)) return false;
  const xr = q.x_range;
  const yr = q.y_range;
  if (!isPair(xr) || !isPair(yr) || xr[0] >= xr[1] || yr[0] >= yr[1]) return false;
  if ([...xr, ...yr].some((v) => Math.abs(v) > 50)) return false;
  if (![1, 2, 5, 10].includes(q.grid_step as number)) return false;
  const ax = q.axis as Record<string, unknown> | undefined;
  if (
    !ax ||
    !["x", "time", "distance"].includes(String(ax.x)) ||
    !["y", "price", "distance"].includes(String(ax.y))
  )
    return false;
  if (q.mode === "show_solution") {
    const s = q.solution as { lines?: unknown; point?: unknown } | undefined;
    return (
      !!s &&
      Array.isArray(s.lines) &&
      s.lines.every((l) => isSeg(l) && typeof (l as SolutionLine).tex === "string") &&
      (s.point === null || (typeof s.point === "object" && isNum((s.point as { x?: unknown }).x)))
    );
  }
  if (FORBIDDEN.some((k) => k in q) || "solution" in q) return false; // a student-acting payload never carries the answer
  if (!isNum(q.snap) || q.snap <= 0) return false;
  const hs = q.handles;
  if (
    hs !== undefined &&
    !(Array.isArray(hs) && hs.length <= 2 && hs.every((h) => isNum(h?.x) && isNum(h?.y)))
  )
    return false;
  if (
    q.segments !== undefined &&
    !(Array.isArray(q.segments) && q.segments.length <= 3 && q.segments.every(isSeg))
  )
    return false;
  const handleMode = ["build_line", "fit_line", "find_intersection"].includes(q.mode as string);
  if (handleMode ? !hs?.length : !isNum((q.marker as { x?: unknown } | undefined)?.x)) return false;
  return true;
}

/** A number with a true minus sign (U+2212), as the tick labels and the readout show it. */
export const fmt = (n: number): string => String(Math.round(n * 1e6) / 1e6).replace("-", "−");
const pt = (x: number, y: number) => `(${fmt(x)}, ${fmt(y)})`;

/** Grid thinning (spec constraint 6): at most 40 drawn lines per axis (every k-th, k the smallest of 1, 2, 5, 10 that fits)
 * and at most 12 labelled ticks. The snap lattice is unchanged. */
export function gridLines(lo: number, hi: number, step: number): { values: number[]; labelled: Set<number> } {
  const count = Math.round((hi - lo) / step);
  const every = [1, 2, 5, 10].find((k) => Math.floor(count / k) + 1 <= 40) ?? 10;
  const values: number[] = [];
  for (let i = 0; i <= count; i += every) values.push(lo + i * step);
  const stride = Math.ceil(values.length / 12);
  return { values, labelled: new Set(values.filter((_, i) => i % stride === 0)) };
}

const W = 400;
const PADL = 40;
const PADR = 14;
const PADT = 12;
const PADB = 28;
const PW = W - PADL - PADR;
const HIT = 28; // viewBox units: about 44 px at the smallest supported width
const THROTTLE_MS = 1000;
const DASH = [undefined, "7 4", "2 4"];
const WIDTH = [2.5, 2, 2];

type P = { x: number; y: number };
type Dir4 = "xdec" | "xinc" | "yinc" | "ydec";

interface Props {
  payload: FunctionGrapherPayload;
  lang: Lang;
  /** Sends one committed event (interaction, answer or reset) to the server; resolves with the verdict. */
  onSubmit: (s: GrapherSubmission) => Promise<GrapherResult>;
  /** Clock for the client throttle (tests inject a fake). */
  now?: () => number;
}

export function FunctionGrapher({ payload, lang, onSubmit, now = Date.now }: Props) {
  const dir = dirOf(lang);
  const L = (k: StringKey, p: Record<string, string> = {}) => t(k, lang, p);
  const uid = useId();
  const [xlo, xhi] = payload.x_range;
  const [ylo, yhi] = payload.y_range;
  const mode = payload.mode;
  const solving = mode === "show_solution";
  const handleMode = ["build_line", "fit_line", "find_intersection"].includes(mode);
  const snapV = payload.snap ?? payload.grid_step;
  const PH = Math.min(360, Math.max(160, (PW * (yhi - ylo)) / (xhi - xlo)));
  const H = PADT + PH + PADB;
  const sx = (v: number) => PADL + ((v - xlo) / (xhi - xlo)) * PW;
  const sy = (v: number) => PADT + PH - ((v - ylo) / (yhi - ylo)) * PH;
  const axisX = sy(Math.min(yhi, Math.max(ylo, 0)));
  const axisY = sx(Math.min(xhi, Math.max(xlo, 0)));
  const gx = gridLines(xlo, xhi, payload.grid_step);
  const gy = gridLines(ylo, yhi, payload.grid_step);

  const segs = payload.segments ?? [];
  const seg0 = segs[0];
  const start: P[] = (payload.handles ?? []).map((h) => ({ x: h.x, y: h.y }));
  const [hs, setHs] = useState<P[]>(start);
  const [mx, setMx] = useState<number>(payload.marker?.x ?? 0);
  const [sel, setSel] = useState(0);
  const [verdict, setVerdict] = useState<GrapherResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);
  const live = useRef({ hs: start, mx });
  const committed = useRef({ hs: start, mx });
  const dirty = useRef(false);
  const lastSent = useRef(0);
  const dragging = useRef<number | null>(null);
  const svgRef = useRef<SVGSVGElement>(null);
  const locked = verdict === "correct" || busy;
  const given = payload.points ?? [];

  const clamp = (v: number, lo: number, hi: number) => Math.min(hi, Math.max(lo, v));
  const snapTo = (v: number, lo: number, hi: number) => clamp(Math.round(v / snapV) * snapV, lo, hi);
  const yOnSeg = (x: number) =>
    seg0 ? seg0.y1 + ((x - seg0.x1) * (seg0.y2 - seg0.y1)) / (seg0.x2 - seg0.x1) : 0;
  const markerX = (v: number) => {
    const lo = seg0 ? Math.ceil(seg0.x1 / snapV - 1e-9) * snapV : xlo;
    const hi = seg0 ? Math.floor(seg0.x2 / snapV + 1e-9) * snapV : xhi;
    return clamp(Math.round(v / snapV) * snapV, lo, hi);
  };

  const apply = (nextH: P[], nextM: number) => {
    live.current = { hs: nextH, mx: nextM };
    dirty.current = true;
    setHs(nextH);
    setMx(nextM);
    setVerdict(null);
  };
  const moveHandle = (i: number, x: number, y: number) => {
    if (locked) return;
    apply(
      live.current.hs.map((h, j) => (j === i ? { x: snapTo(x, xlo, xhi), y: snapTo(y, ylo, yhi) } : h)),
      live.current.mx,
    );
  };
  const moveMarker = (x: number) => {
    if (!locked) apply(live.current.hs, markerX(x));
  };
  /** A committed move (pointer up, Enter, nudge press, key release): at most one `interaction` per second. */
  const commit = () => {
    if (!dirty.current) return;
    dirty.current = false;
    committed.current = live.current;
    const t0 = now();
    if (t0 - lastSent.current < THROTTLE_MS) return;
    lastSent.current = t0;
    void onSubmit({ artifact_id: payload.artifact_id, kind: "interaction" }).catch(() => undefined);
  };
  const revert = () => {
    dirty.current = false;
    live.current = committed.current;
    setHs(committed.current.hs);
    setMx(committed.current.mx);
  };

  const fromPointer = (clientX: number, clientY: number): P | null => {
    const box = svgRef.current?.getBoundingClientRect();
    if (!box || box.width === 0 || box.height === 0) return null;
    const x = ((clientX - box.left) / box.width) * W;
    const y = ((clientY - box.top) / box.height) * H;
    return { x: xlo + ((x - PADL) / PW) * (xhi - xlo), y: ylo + ((PADT + PH - y) / PH) * (yhi - ylo) };
  };
  const onDrag = (e: React.PointerEvent) => {
    const v = fromPointer(e.clientX, e.clientY);
    if (!v || dragging.current === null) return;
    if (dragging.current === -1) moveMarker(v.x);
    else moveHandle(dragging.current, v.x, v.y);
  };
  const endDrag = () => {
    if (dragging.current !== null) commit();
    dragging.current = null;
  };
  const startDrag = (e: React.PointerEvent, i: number) => {
    if (locked) return;
    dragging.current = i;
    if (i >= 0) setSel(i);
    svgRef.current?.setPointerCapture?.(e.pointerId);
  };

  // Keys act on values, not on screen sides: ArrowLeft/ArrowRight are smaller/larger x in both languages (the canvas is LTR).
  const onKey = (e: React.KeyboardEvent, i: number) => {
    const step: Record<string, [number, number]> = {
      ArrowRight: [snapV, 0],
      ArrowLeft: [-snapV, 0],
      ArrowUp: [0, snapV],
      ArrowDown: [0, -snapV],
    };
    if (e.key === "Escape") revert();
    else if (e.key === "Enter") commit();
    else if (e.key in step) {
      const [dx, dy] = step[e.key]!;
      if (i === -1) moveMarker(live.current.mx + dx);
      else {
        const h = live.current.hs[i]!;
        moveHandle(i, h.x + dx, h.y + dy);
      }
    } else if (i === -1 && e.key === "Home") moveMarker(-1e9);
    else if (i === -1 && e.key === "End") moveMarker(1e9);
    else return;
    e.preventDefault();
  };
  const onKeyUp = (e: React.KeyboardEvent) => {
    if (e.key.startsWith("Arrow") || e.key === "Home" || e.key === "End") commit(); // a held key commits on release
  };
  const nudge = (d: Dir4) => {
    const h = live.current.hs[sel];
    if (!h || locked) return;
    const dx = d === "xinc" ? snapV : d === "xdec" ? -snapV : 0;
    const dy = d === "yinc" ? snapV : d === "ydec" ? -snapV : 0;
    moveHandle(sel, h.x + dx, h.y + dy);
    commit();
  };
  const onePoint = mode === "build_line" && given.length === 1;
  const h0 = hs[0];
  const h1 = hs[1];
  const checkOk =
    !!h0 &&
    (mode === "find_intersection" ||
      (onePoint
        ? !(h0.x === given[0]!.x && h0.y === given[0]!.y)
        : !!h1 && (mode === "fit_line" ? h0.x !== h1.x : h0.x !== h1.x || h0.y !== h1.y)));

  const check = async () => {
    if (!checkOk || locked) return;
    setBusy(true);
    setFailed(false);
    const sub: GrapherSubmission =
      mode === "find_intersection"
        ? { artifact_id: payload.artifact_id, kind: "answer_submitted", point: [h0!.x, h0!.y] }
        : {
            artifact_id: payload.artifact_id,
            kind: "answer_submitted",
            handles: hs.map((h) => [h.x, h.y] as [number, number]),
          };
    try {
      setVerdict(await onSubmit(sub));
    } catch {
      setFailed(true); // nothing is lost: the handles stay
    } finally {
      setBusy(false);
    }
  };
  const reset = () => {
    if (locked) return; // a solved artifact cannot be reset (D-S13-01)
    const had = dirty.current || verdict !== null || JSON.stringify(hs) !== JSON.stringify(start);
    const m0 = payload.marker?.x ?? 0;
    live.current = { hs: start, mx: m0 };
    committed.current = live.current;
    dirty.current = false;
    setHs(start);
    setMx(m0);
    setSel(0);
    setVerdict(null);
    setFailed(false);
    if (had) void onSubmit({ artifact_id: payload.artifact_id, kind: "reset" }).catch(() => undefined);
  };

  const iso = (s: string) => `$${s}$`;
  const name = (i: number) => L("gr.markerName", { n: String(i + 1) });
  const readout = (n: string, x: number, y: number) => L("gr.readout", { name: n, pt: iso(pt(x, y)) });
  const plain = (n: string, x: number, y: number) => L("gr.readout", { name: n, pt: pt(x, y) });
  const axisCaption = (which: "x" | "y") => {
    const key = payload.axis[which];
    return key === "x" || key === "y"
      ? L(which === "x" ? "gr.axis.x" : "gr.axis.y", { v: iso(which) })
      : L(`gr.axis.${key}` as StringKey);
  };
  const legendNeeded = (solving ? (payload.solution?.lines.length ?? 0) : segs.length) > 1;
  const feedback =
    verdict === "correct"
      ? L("gr.feedbackCorrect")
      : verdict === "partial"
        ? L("gr.feedbackPartial")
        : verdict === "incorrect"
          ? L("gr.feedbackIncorrect")
          : "";
  const drawn: Seg[] = solving ? (payload.solution?.lines ?? []) : segs;
  const markerPos = mode === "read_slope_intercept" || mode === "model_situation" || mode === "investigate";
  const describe = [
    ...drawn.map((s) => L("gr.describeLine", { id: s.id })),
    ...given
      .filter((g) => g.label)
      .map((g) => L("gr.describePoint", { label: g.label!, pt: iso(pt(g.x, g.y)) })),
    ...(handleMode ? hs.map((h, i) => readout(name(i), h.x, h.y)) : []),
    ...(markerPos ? [readout(name(0), mx, yOnSeg(mx))] : []),
  ].join(" ");
  const focusName = markerPos ? 0 : sel;
  const focusPos: P | null = markerPos ? { x: mx, y: yOnSeg(mx) } : (hs[sel] ?? null);

  return (
    <figure className="artifact function-grapher" data-template="function-grapher" lang={lang} dir={dir}>
      <figcaption className="gr-title">{L("gr.title")}</figcaption>
      {onePoint && payload.fixed_slope != null && (
        <p className="gr-given" data-testid="gr-fixed-slope">
          <MathText text={L("gr.fixedSlope", { m: iso(fmt(payload.fixed_slope)) })} dir={dir} />
        </p>
      )}
      <div className="gr-axis-caption gr-axis-y" data-testid="gr-axis-y">
        <MathText text={axisCaption("y")} dir={dir} />
      </div>
      <div className="gr-canvas" dir="ltr" data-testid="gr-canvas">
        <svg
          ref={svgRef}
          viewBox={`0 0 ${W} ${H}`}
          role="img"
          aria-label={L("gr.title")}
          aria-describedby={`${uid}-desc`}
          onPointerMove={onDrag}
          onPointerUp={endDrag}
          onPointerCancel={endDrag}
        >
          <g aria-hidden="true">
            <g stroke="currentColor" strokeWidth="0.5" opacity="0.18" data-testid="gr-grid">
              {gx.values.map((v) => (
                <line key={`x${v}`} x1={sx(v)} x2={sx(v)} y1={PADT} y2={PADT + PH} data-gridx={v} />
              ))}
              {gy.values.map((v) => (
                <line key={`y${v}`} x1={PADL} x2={PADL + PW} y1={sy(v)} y2={sy(v)} data-gridy={v} />
              ))}
            </g>
            <line x1={PADL} x2={PADL + PW} y1={axisX} y2={axisX} stroke="currentColor" strokeWidth="1.5" />
            <line x1={axisY} x2={axisY} y1={PADT} y2={PADT + PH} stroke="currentColor" strokeWidth="1.5" />
          </g>
          {gx.values
            .filter((v) => gx.labelled.has(v))
            .map((v) => (
              <text
                key={`tx${v}`}
                x={sx(v)}
                y={PADT + PH + 16}
                textAnchor="middle"
                fontSize="11"
                fill="currentColor"
                data-xtick={v}
              >
                {fmt(v)}
              </text>
            ))}
          {gy.values
            .filter((v) => gy.labelled.has(v))
            .map((v) => (
              <text
                key={`ty${v}`}
                x={PADL - 5}
                y={sy(v) + 4}
                textAnchor="end"
                fontSize="11"
                fill="currentColor"
                data-ytick={v}
              >
                {fmt(v)}
              </text>
            ))}
          {drawn.map((s, i) => (
            <line
              key={s.id}
              x1={sx(s.x1)}
              y1={sy(s.y1)}
              x2={sx(s.x2)}
              y2={sy(s.y2)}
              stroke="currentColor"
              strokeWidth={WIDTH[i % 3]}
              strokeDasharray={DASH[i % 3]}
              data-testid={`gr-line-${s.id}`}
              aria-hidden="true"
            />
          ))}
          {given.map((g, i) => (
            <g key={`p${i}`} data-testid="gr-given" aria-hidden="true">
              <circle cx={sx(g.x)} cy={sy(g.y)} r="5" fill="currentColor" />
              {g.label && (
                <text x={sx(g.x) + 8} y={sy(g.y) - 8} fontSize="13" fontWeight="700" fill="currentColor">
                  {g.label}
                </text>
              )}
            </g>
          ))}
          {solving &&
            payload.solution?.lines.flatMap((l) =>
              l.axis_points.map((a) => (
                <circle
                  key={`${l.id}${a.axis}`}
                  cx={sx(a.x)}
                  cy={sy(a.y)}
                  r="4"
                  fill="var(--surface, #fff)"
                  stroke="currentColor"
                  strokeWidth="2"
                />
              )),
            )}
          {solving && payload.solution?.point && (
            <circle
              cx={sx(payload.solution.point.x)}
              cy={sy(payload.solution.point.y)}
              r="5"
              fill="currentColor"
            />
          )}
          {handleMode &&
            hs.map((h, i) => (
              <g
                key={`h${i}`}
                role="slider"
                tabIndex={0}
                aria-label={name(i)}
                aria-valuemin={xlo}
                aria-valuemax={xhi}
                aria-valuenow={h.x}
                aria-valuetext={plain(name(i), h.x, h.y)}
                aria-disabled={locked}
                className="gr-handle"
                data-testid={`gr-handle-${i + 1}`}
                data-x={h.x}
                data-y={h.y}
                onFocus={() => setSel(i)}
                onKeyDown={(e) => onKey(e, i)}
                onKeyUp={onKeyUp}
                onPointerDown={(e) => startDrag(e, i)}
              >
                <circle cx={sx(h.x)} cy={sy(h.y)} r={HIT} fill="transparent" />
                <circle
                  cx={sx(h.x)}
                  cy={sy(h.y)}
                  r="11"
                  fill="var(--surface, #fff)"
                  stroke="currentColor"
                  strokeWidth="2.5"
                />
                <text
                  x={sx(h.x)}
                  y={sy(h.y) + 4}
                  textAnchor="middle"
                  fontSize="12"
                  fontWeight="700"
                  fill="currentColor"
                >
                  {i + 1}
                </text>
              </g>
            ))}
          {markerPos && (
            <g
              role="slider"
              tabIndex={0}
              aria-label={name(0)}
              aria-valuemin={seg0?.x1 ?? xlo}
              aria-valuemax={seg0?.x2 ?? xhi}
              aria-valuenow={mx}
              aria-valuetext={plain(name(0), mx, yOnSeg(mx))}
              aria-disabled={locked}
              className="gr-handle"
              data-testid="gr-marker"
              data-x={mx}
              data-y={yOnSeg(mx)}
              onKeyDown={(e) => onKey(e, -1)}
              onKeyUp={onKeyUp}
              onPointerDown={(e) => startDrag(e, -1)}
            >
              <circle cx={sx(mx)} cy={sy(yOnSeg(mx))} r={HIT} fill="transparent" />
              <circle
                cx={sx(mx)}
                cy={sy(yOnSeg(mx))}
                r="8"
                fill="var(--surface, #fff)"
                stroke="currentColor"
                strokeWidth="2.5"
              />
            </g>
          )}
        </svg>
      </div>
      <div className="gr-axis-caption gr-axis-x" data-testid="gr-axis-x">
        <MathText text={axisCaption("x")} dir={dir} />
      </div>
      {legendNeeded && (
        <ul className="gr-legend" data-testid="gr-legend">
          {drawn.map((s, i) => (
            <li key={s.id}>
              <svg width="28" height="8" aria-hidden="true">
                <line
                  x1="0"
                  x2="28"
                  y1="4"
                  y2="4"
                  stroke="currentColor"
                  strokeWidth={WIDTH[i % 3]}
                  strokeDasharray={DASH[i % 3]}
                />
              </svg>{" "}
              {L("gr.legendLine", { id: s.id })}
            </li>
          ))}
        </ul>
      )}
      <p id={`${uid}-desc`} className="visually-hidden" data-testid="gr-describe">
        <MathText text={describe} dir={dir} />
      </p>
      {!solving && focusPos && (
        <p className="gr-readout" role="status" aria-live="polite" data-testid="gr-readout">
          <MathText text={readout(name(focusName), focusPos.x, focusPos.y)} dir={dir} />
        </p>
      )}
      {solving && payload.solution && (
        <ul className="gr-solution" data-testid="gr-solution">
          {payload.solution.lines.map((l) => (
            <li key={l.id}>
              <MathText text={`${L("gr.legendLine", { id: l.id })}: ${iso(l.tex)}`} dir={dir} />
              {l.axis_points.map((a) => (
                <div key={a.axis}>
                  <MathText
                    text={L("gr.solutionAxisPoint", { v: iso(a.axis), pt: iso(pt(a.x, a.y)) })}
                    dir={dir}
                  />
                </div>
              ))}
            </li>
          ))}
          {payload.solution.point && (
            <li>
              <MathText
                text={L("gr.solutionPoint", {
                  pt: iso(pt(payload.solution.point.x, payload.solution.point.y)),
                })}
                dir={dir}
              />
            </li>
          )}
        </ul>
      )}
      {handleMode && (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            void check();
          }}
        >
          <div className="gr-row gr-pad" data-testid="gr-pad">
            <div role="radiogroup" aria-label={L("gr.title")} className="gr-selector">
              {hs.map((_, i) => (
                <label key={i} className="gr-sel">
                  <input
                    type="radio"
                    name={`${uid}-sel`}
                    checked={sel === i}
                    onChange={() => setSel(i)}
                    data-testid={`gr-select-${i + 1}`}
                  />
                  {name(i)}
                </label>
              ))}
            </div>
            <div className="gr-nudges" dir="ltr">
              {(
                [
                  ["xdec", "←", "gr.nudgeDec", "x"],
                  ["xinc", "→", "gr.nudgeInc", "x"],
                  ["yinc", "↑", "gr.nudgeInc", "y"],
                  ["ydec", "↓", "gr.nudgeDec", "y"],
                ] as const
              ).map(([d, glyph, key, v]) => (
                <button
                  key={d}
                  type="button"
                  disabled={locked}
                  onClick={() => nudge(d)}
                  aria-label={L(key, { v })}
                  data-testid={`gr-nudge-${d}`}
                >
                  <span aria-hidden="true">{glyph}</span>
                </button>
              ))}
            </div>
          </div>
          <div className="gr-row">
            <button type="submit" className="primary" disabled={!checkOk || locked} data-testid="gr-check">
              {L("gr.check")}
            </button>
            <button type="button" onClick={reset} disabled={locked} data-testid="gr-reset">
              {L("gr.reset")}
            </button>
          </div>
          <p
            role="status"
            aria-live="polite"
            className={`gr-feedback ${verdict ?? ""}`}
            data-testid="gr-feedback"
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
