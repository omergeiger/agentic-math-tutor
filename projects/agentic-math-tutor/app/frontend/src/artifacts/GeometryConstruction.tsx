// geometry-construction (docs/artifacts/geometry-construction.md "First build scope"): a labelled figure the student works on.
// Modes: label_legs_and_hypotenuse (mark each side of a right triangle as a leg or the hypotenuse), mark_corresponding_parts
// (pair the vertices of two congruent triangles) and show_solution (rung 4 or worked-example mode: the answer drawn on the
// figure, no controls). The figure is an SVG in a dir="ltr" canvas in both languages (never mirrored); it holds Latin vertex
// letters, digits, "?", shapes and the role tag letters a, b, c only, never Hebrew text. All words are HTML from the string table. The payload carries the
// layout, the given sides and the NAME of the unknown side: no role, no length of the unknown, no correspondence before rung 4.
// Marks and pairs live in component state only (no storage, no logging); the server grades one committed "Check".
import { useMemo, useState } from "react";
import { MathText } from "../components/MathText";
import { t } from "../i18n";
import type { StringKey } from "../i18n";
import { dirOf } from "../rendering/language";
import type { Lang } from "../rendering/language";

export type GeometryRole = "leg" | "hypotenuse";
export type GeometryFigureMode = "label_legs_and_hypotenuse" | "mark_corresponding_parts";
type Pt = [number, number];
export interface GeometryFigure {
  labels: string;
  vertices: Record<string, Pt>;
  sides: Record<string, number>;
  right_angle_at?: string;
  unknown?: string;
}
export interface GeometryPayload {
  artifact_id: string;
  template_id: "geometry-construction";
  schema_version: string;
  mode: GeometryFigureMode | "show_solution";
  figure_mode: GeometryFigureMode;
  view: { w: number; h: number };
  figures: GeometryFigure[];
  solution?: { hypotenuse: string; legs: string[] } | { pairs: string[][] };
}
export type GeometrySubmission =
  | { artifact_id: string; kind: "answer_submitted"; roles: Record<string, GeometryRole> }
  | { artifact_id: string; kind: "answer_submitted"; pairs: [string, string][] }
  | { artifact_id: string; kind: "interaction" }
  | { artifact_id: string; kind: "reset" };
export type GeometryResult = "correct" | "partial" | "incorrect" | "none" | "reset";

const isNum = (v: unknown): v is number => typeof v === "number" && Number.isFinite(v);
const FIGURE_MODES = ["label_legs_and_hypotenuse", "mark_corresponding_parts"];
const FORBIDDEN = ["roles", "role", "hypotenuse", "legs", "correspondence", "pairs", "values", "answer"];

const isFigure = (f: unknown, w: number, h: number): f is GeometryFigure => {
  const q = f as Record<string, unknown> | null;
  if (!q || typeof q.labels !== "string" || !/^[A-Z]{3}$/.test(q.labels)) return false;
  const v = q.vertices as Record<string, unknown> | undefined;
  if (!v || Object.keys(v).sort().join("") !== q.labels.split("").sort().join("")) return false;
  const inside = Object.values(v).every(
    (p) =>
      Array.isArray(p) &&
      p.length === 2 &&
      isNum(p[0]) &&
      isNum(p[1]) &&
      p[0] >= 0 &&
      p[0] <= w &&
      p[1] >= 0 &&
      p[1] <= h,
  );
  const s = q.sides as Record<string, unknown> | undefined;
  const sidesOk =
    !!s &&
    Object.entries(s).every(
      ([k, n]) =>
        /^[A-Z]{2}$/.test(k) && isNum(n) && n > 0 && [...k].every((c) => (q.labels as string).includes(c)),
    );
  const right = q.right_angle_at;
  const unknown = q.unknown;
  return (
    inside &&
    sidesOk &&
    (right === undefined || (typeof right === "string" && (q.labels as string).includes(right))) &&
    (unknown === undefined || (typeof unknown === "string" && /^[A-Z]{2}$/.test(unknown) && !(unknown in s!)))
  );
};

/** Defense in depth (ADR-0007): the same bounds as geometry-construction.schema.json for the fields the client reads, and no
 * answer-bearing key outside `show_solution`. */
export function isGeometryPayload(p: unknown): p is GeometryPayload {
  if (typeof p !== "object" || p === null) return false;
  const q = p as Record<string, unknown>;
  if (q.template_id !== "geometry-construction" || q.schema_version !== "0.1") return false;
  if (typeof q.artifact_id !== "string" || !FIGURE_MODES.includes(String(q.figure_mode))) return false;
  if (q.mode !== "show_solution" && q.mode !== q.figure_mode) return false;
  const view = q.view as Record<string, unknown> | undefined;
  if (
    !view ||
    !isNum(view.w) ||
    !isNum(view.h) ||
    view.w <= 0 ||
    view.h <= 0 ||
    view.w > 2000 ||
    view.h > 2000
  )
    return false;
  const figs = q.figures;
  const want = q.figure_mode === "label_legs_and_hypotenuse" ? 1 : 2;
  if (
    !Array.isArray(figs) ||
    figs.length !== want ||
    !figs.every((f) => isFigure(f, view.w as number, view.h as number))
  )
    return false;
  if (q.mode !== "show_solution") return !("solution" in q) && FORBIDDEN.every((k) => !(k in q));
  const s = q.solution as Record<string, unknown> | undefined;
  if (!s) return false;
  if (q.figure_mode === "label_legs_and_hypotenuse")
    return (
      typeof s.hypotenuse === "string" &&
      /^[A-Z]{2}$/.test(s.hypotenuse) &&
      Array.isArray(s.legs) &&
      s.legs.length === 2 &&
      s.legs.every((l) => typeof l === "string" && /^[A-Z]{2}$/.test(l))
    );
  return (
    Array.isArray(s.pairs) &&
    s.pairs.length === 3 &&
    s.pairs.every(
      (x) => Array.isArray(x) && x.length === 2 && x.every((c) => typeof c === "string" && /^[A-Z]$/.test(c)),
    )
  );
}

const iso = (s: string) => `$${s}$`;
const sideKey = (a: string, b: string) => [a, b].sort().join("");
/** The three sides of a figure in the fixed keyboard order (AB, BC, AC for the labels ABC). */
const sidesOf = (f: GeometryFigure): string[] => {
  const [a, b, c] = f.labels.split("") as [string, string, string];
  return [sideKey(a, b), sideKey(b, c), sideKey(a, c)];
};
const r1 = (n: number) => Math.round(n * 10) / 10;
const unit = (dx: number, dy: number): Pt => {
  const d = Math.hypot(dx, dy) || 1;
  return [dx / d, dy / d];
};
const centroid = (f: GeometryFigure): Pt => {
  const pts = Object.values(f.vertices);
  return [pts.reduce((s, p) => s + p[0], 0) / pts.length, pts.reduce((s, p) => s + p[1], 0) / pts.length];
};
/** `p` pushed `d` away from the figure's centroid (label and tag positions). */
const outward = (f: GeometryFigure, p: Pt, d: number): Pt => {
  const c = centroid(f);
  const [ux, uy] = unit(p[0] - c[0], p[1] - c[1]);
  return [r1(p[0] + ux * d), r1(p[1] + uy * d)];
};
const MARK_SHAPES = ["circle", "square", "triangle"] as const;

// ---- layout (ruling 10): tag size in rendered pixels, collision check, viewBox = union of everything + margin ---------------
const REF_PX = 320; // rendered figure width at a 360 px screen (worst case); wider screens only make tags larger
const TAG_PX = 22; // minimum tag diameter in rendered pixels
const LETTER_PX = 14; // minimum tag letter size in rendered pixels
const MARGIN = 6;
const GAP = 2;
interface Box {
  cx: number;
  cy: number;
  hw: number;
  hh: number;
}
const apart = (a: Box, b: Box) =>
  Math.abs(a.cx - b.cx) >= a.hw + b.hw + GAP || Math.abs(a.cy - b.cy) >= a.hh + b.hh + GAP;
interface SideLayout {
  tag: Box;
  lab: Pt;
}
interface Layout {
  vb: { x: number; y: number; w: number; h: number };
  verts: Record<string, Pt>[]; // scaled vertices per figure
  sides: Record<string, SideLayout>[];
  letters: Record<string, Pt>[];
  pairTags: Record<string, Pt>[];
  r: number; // tag radius in viewBox units
  font: number; // tag letter size in viewBox units
}

const labelBox = (at: Pt, text: string): Box => ({ cx: at[0], cy: at[1], hw: 6.5 * text.length + 2, hh: 11 });

function layoutAt(
  figs: GeometryFigure[],
  labelling: boolean,
  k: number,
  r: number,
): { l: Layout; ok: boolean } {
  let ok = true;
  const verts: Layout["verts"] = [];
  const sidesL: Layout["sides"] = [];
  const letters: Layout["letters"] = [];
  const pairTags: Layout["pairTags"] = [];
  const all: Box[] = [];
  for (const f of figs) {
    const c = centroid(f);
    const sv: Record<string, Pt> = {};
    for (const [n, p] of Object.entries(f.vertices))
      sv[n] = [r1(c[0] + (p[0] - c[0]) * k), r1(c[1] + (p[1] - c[1]) * k)];
    const g: GeometryFigure = { ...f, vertices: sv };
    verts.push(sv);
    const lt: Record<string, Pt> = {};
    const pt: Record<string, Pt> = {};
    const fixed: Box[] = [];
    for (const n of f.labels.split("")) {
      lt[n] = outward(g, sv[n]!, 20);
      fixed.push({ cx: lt[n]![0], cy: lt[n]![1], hw: 10, hh: 11 });
      if (!labelling) {
        pt[n] = outward(g, sv[n]!, 40);
        all.push({ cx: pt[n]![0], cy: pt[n]![1], hw: 11, hh: 11 });
      }
      all.push({ cx: sv[n]![0], cy: sv[n]![1], hw: 9, hh: 9 });
    }
    letters.push(lt);
    pairTags.push(pt);
    const sl: Record<string, SideLayout> = {};
    const placedTags: Box[] = [];
    if (labelling) {
      for (const s of sidesOf(f)) {
        const [a, b] = [sv[s[0]!]!, sv[s[1]!]!];
        const mid: Pt = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
        const text = f.unknown === s ? "?" : String(f.sides[s] ?? "");
        const lab = outward(g, mid, r + 18);
        const lb = labelBox(lab, text);
        fixed.push(lb);
        // slide the tag along the side within 35 to 65 percent until it clears every label and tag
        let tag: Box | null = null;
        for (const t0 of [0.5, 0.45, 0.55, 0.4, 0.6, 0.35, 0.65]) {
          const at: Pt = [a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0];
          const cand: Box = { cx: r1(at[0]), cy: r1(at[1]), hw: r, hh: r };
          if (fixed.every((x) => apart(cand, x)) && placedTags.every((x) => apart(cand, x))) {
            tag = cand;
            break;
          }
        }
        if (!tag) {
          ok = false;
          tag = { cx: r1(mid[0]), cy: r1(mid[1]), hw: r, hh: r };
        }
        placedTags.push(tag);
        sl[s] = { tag, lab };
      }
      // the final check also covers tags against later labels
      const boxes = [...fixed, ...placedTags];
      for (let i = 0; i < boxes.length; i++)
        for (let j = i + 1; j < boxes.length; j++) if (!apart(boxes[i]!, boxes[j]!)) ok = false;
    }
    sidesL.push(sl);
    all.push(...fixed, ...placedTags);
  }
  let x0 = Infinity,
    y0 = Infinity,
    x1 = -Infinity,
    y1 = -Infinity;
  for (const b of all) {
    x0 = Math.min(x0, b.cx - b.hw);
    x1 = Math.max(x1, b.cx + b.hw);
    y0 = Math.min(y0, b.cy - b.hh);
    y1 = Math.max(y1, b.cy + b.hh);
  }
  for (const sv of verts)
    for (const p of Object.values(sv)) {
      x0 = Math.min(x0, p[0] - 9);
      x1 = Math.max(x1, p[0] + 9);
      y0 = Math.min(y0, p[1] - 9);
      y1 = Math.max(y1, p[1] + 9);
    }
  const vb = {
    x: r1(x0 - MARGIN),
    y: r1(y0 - MARGIN),
    w: r1(x1 - x0 + 2 * MARGIN),
    h: r1(y1 - y0 + 2 * MARGIN),
  };
  return { l: { vb, verts, sides: sidesL, letters, pairTags, r, font: (LETTER_PX * vb.w) / REF_PX }, ok };
}

/** Tags sized in rendered pixels (the unit-per-pixel factor depends on the viewBox width, so iterate), figure scaled down
 * until nothing overlaps (never overlaps), viewBox = union of figure, labels and tags plus a margin. */
export function computeLayout(figs: GeometryFigure[], labelling: boolean): Layout {
  let last: Layout | null = null;
  for (let k = 1; k > 0.3; k *= 0.92) {
    let r = TAG_PX / 2;
    let res = layoutAt(figs, labelling, k, r);
    for (let i = 0; i < 4; i++) {
      r = r1((TAG_PX / 2) * (res.l.vb.w / REF_PX));
      res = layoutAt(figs, labelling, k, r);
    }
    last = res.l;
    if (res.ok) return res.l;
  }
  return last!;
}

function Shape({
  kind,
  at,
  r = 7,
  className = "gc-mark",
}: {
  kind: (typeof MARK_SHAPES)[number];
  at: Pt;
  r?: number;
  className?: string;
}) {
  const [x, y] = at;
  if (kind === "circle") return <circle cx={x} cy={y} r={r} className={className} />;
  if (kind === "square")
    return <rect x={x - r} y={y - r} width={2 * r} height={2 * r} className={className} />;
  return <polygon points={`${x},${y - r} ${x + r},${y + r} ${x - r},${y + r}`} className={className} />;
}

interface Props {
  payload: GeometryPayload;
  lang: Lang;
  /** Sends one committed event (a mark or pair change, a check, a reset) to the server; resolves with the verdict. */
  onSubmit: (s: GeometrySubmission) => Promise<GeometryResult>;
}

export function GeometryConstruction({ payload, lang, onSubmit }: Props) {
  const dir = dirOf(lang);
  const L = (k: StringKey, p: Record<string, string> = {}) => t(k, lang, p);
  const solving = payload.mode === "show_solution";
  const labelling = payload.figure_mode === "label_legs_and_hypotenuse";
  const [fig1, fig2] = payload.figures as [GeometryFigure, GeometryFigure | undefined];

  const [selected, setSelected] = useState<string | null>(null); // a side (labelling) or a vertex (pairing)
  const [roles, setRoles] = useState<Record<string, GeometryRole>>({});
  const [pairs, setPairs] = useState<[string, string][]>([]);
  const [verdict, setVerdict] = useState<GeometryResult | null>(null);
  const [announce, setAnnounce] = useState("");
  const [solved, setSolved] = useState(false);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);

  const layout = useMemo(() => computeLayout(payload.figures, labelling), [payload.figures, labelling]);

  const frozen = solved || busy;
  const sides = sidesOf(fig1);
  const marked = sides.filter((s) => roles[s] !== undefined).length;
  const canCheck = !frozen && (labelling ? marked === 3 : pairs.length === 3);
  const touched = labelling ? marked > 0 : pairs.length > 0;

  // A reply of "none" (event cap, ruling 11) only means "not recorded": the local mark stays, no message, no error.
  const tell = () =>
    void onSubmit({ artifact_id: payload.artifact_id, kind: "interaction" }).catch(() => undefined);
  const clearVerdict = () => setVerdict(null);

  // ---- labelling ----------------------------------------------------------------------------------------------------------
  const roleLabel = (r: GeometryRole | undefined) => (r ? L(`gc.role.${r}`) : L("gc.role.unset"));
  const pickSide = (s: string) => {
    if (frozen) return;
    setSelected((cur) => (cur === s ? null : s));
  };
  const markSide = (r: GeometryRole) => {
    if (frozen || selected === null) return;
    setRoles((cur) => {
      const next: Record<string, GeometryRole> = { ...cur, [selected]: r };
      if (r === "hypotenuse")
        for (const s of sides) if (s !== selected && next[s] === "hypotenuse") delete next[s]; // one hypotenuse
      return next;
    });
    setAnnounce(L("gc.announce.role", { k: iso(selected), role: L(`gc.role.${r}`) }));
    clearVerdict();
    tell();
  };

  // ---- pairing ------------------------------------------------------------------------------------------------------------
  const firstOf = (v: string) => fig1.labels.includes(v);
  const pickVertex = (v: string) => {
    if (frozen) return;
    if (selected === null || firstOf(selected) === firstOf(v)) {
      setSelected(selected === v ? null : v);
      return;
    }
    const [a, b] = firstOf(v) ? [v, selected] : [selected, v];
    const next: [string, string][] = [...pairs.filter(([x, y]) => x !== a && y !== b), [a, b]];
    setPairs(next);
    setSelected(null);
    setAnnounce(L("gc.announce.pair", { i: String(next.length), a: iso(a), b: iso(b) }));
    clearVerdict();
    tell();
  };
  const removePair = (i: number) => {
    if (frozen) return;
    setPairs((ps) => ps.filter((_, k) => k !== i));
    clearVerdict();
    tell();
  };

  const check = async () => {
    if (!canCheck) return;
    setBusy(true);
    setFailed(false);
    try {
      const out = await onSubmit(
        labelling
          ? {
              artifact_id: payload.artifact_id,
              kind: "answer_submitted",
              roles: Object.fromEntries(sides.map((s) => [s, roles[s]!])) as Record<string, GeometryRole>,
            }
          : { artifact_id: payload.artifact_id, kind: "answer_submitted", pairs },
      );
      if (out === "none") return; // not graded or recorded (ruling 11): the marks stay, nothing is shown
      setVerdict(out);
      if (out === "correct") setSolved(true);
    } catch {
      setFailed(true); // nothing is lost: the marks stay
    } finally {
      setBusy(false);
    }
  };

  const reset = () => {
    if (frozen) return; // a solved figure cannot be reset
    const had = touched || verdict !== null;
    setRoles({});
    setPairs([]);
    setSelected(null);
    setVerdict(null);
    setAnnounce("");
    setFailed(false);
    if (had) void onSubmit({ artifact_id: payload.artifact_id, kind: "reset" }).catch(() => undefined);
  };

  const feedback =
    verdict === "correct"
      ? L("gc.feedbackCorrect")
      : verdict === "partial"
        ? L("gc.feedbackPartial")
        : verdict === "incorrect"
          ? L("gc.feedbackIncorrect")
          : "";

  // ---- the drawing --------------------------------------------------------------------------------------------------------
  const sol = solving ? payload.solution : undefined;
  const solHyp = sol && "hypotenuse" in sol ? sol.hypotenuse : null;
  const solPairs = sol && "pairs" in sol ? sol.pairs : [];
  const shownRoles: Record<string, GeometryRole | undefined> = solHyp
    ? Object.fromEntries(sides.map((s) => [s, s === solHyp ? "hypotenuse" : "leg"]))
    : roles;
  const shownPairs: string[][] = solving ? solPairs : pairs;
  const pairIndex = (v: string) => shownPairs.findIndex((p) => p.includes(v));
  // role tag letters (ruling 10): c for the hypotenuse, a then b for the legs by side key; only for roles that are shown
  const tagLetter: Record<string, string> = {};
  if (labelling) {
    const legs = sides.filter((x) => shownRoles[x] === "leg").sort();
    legs.forEach((x, i) => (tagLetter[x] = i === 0 ? "a" : "b"));
    for (const x of sides) if (shownRoles[x] === "hypotenuse") tagLetter[x] = "c";
  }
  const legend = (["a", "b", "c"] as const)
    .filter((c) => Object.values(tagLetter).includes(c))
    .map((c) => ({ c, role: c === "c" ? ("hypotenuse" as const) : ("leg" as const) }));

  const drawFigure = (f0: GeometryFigure, fi: number) => {
    const f: GeometryFigure = { ...f0, vertices: layout.verts[fi]! };
    const v = f.vertices;
    const sl = layout.sides[fi] ?? {};
    const outline = f.labels
      .split("")
      .map((c) => v[c]!.join(","))
      .join(" ");
    const right = f.right_angle_at;
    const others = right ? f.labels.split("").filter((c) => c !== right) : [];
    return (
      <g key={f.labels} data-testid={`gc-fig-${fi}`}>
        <polygon points={outline} className="gc-body" />
        {sidesOf(f).map((s) => {
          const [a, b] = [v[s[0]!]!, v[s[1]!]!];
          const mid: Pt = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
          const role = labelling ? shownRoles[s] : undefined;
          const lab = sl[s]?.lab ?? outward(f, mid, 18);
          const length = f.sides[s];
          return (
            <g key={s} data-side={s}>
              <line
                x1={a[0]}
                y1={a[1]}
                x2={b[0]}
                y2={b[1]}
                className={`gc-side${role ? ` gc-${role}` : ""}${selected === s ? " gc-picked" : ""}`}
              />
              {labelling && !solving && (
                <line
                  x1={a[0]}
                  y1={a[1]}
                  x2={b[0]}
                  y2={b[1]}
                  className="gc-hit"
                  onClick={() => pickSide(s)}
                  aria-hidden="true"
                />
              )}
              {role && sl[s] && (
                <g data-testid={`gc-role-tag-${s}`} data-role-tag={tagLetter[s]}>
                  <Shape
                    kind={role === "hypotenuse" ? "square" : "circle"}
                    at={[sl[s]!.tag.cx, sl[s]!.tag.cy]}
                    r={layout.r}
                    className="gc-mark gc-tagshape"
                  />
                  <text
                    x={sl[s]!.tag.cx}
                    y={sl[s]!.tag.cy}
                    className="gc-role-tag"
                    style={{ fontSize: layout.font }}
                    textAnchor="middle"
                    dominantBaseline="central"
                  >
                    {tagLetter[s]}
                  </text>
                </g>
              )}
              {labelling && (length !== undefined || f.unknown === s) && (
                <text x={lab[0]} y={lab[1]} className="gc-len" textAnchor="middle" dominantBaseline="middle">
                  {f.unknown === s ? "?" : length}
                </text>
              )}
            </g>
          );
        })}
        {right && others.length === 2 && (
          <path
            className="gc-right"
            d={(() => {
              const p = v[right]!;
              const [u1x, u1y] = unit(v[others[0]!]![0] - p[0], v[others[0]!]![1] - p[1]);
              const [u2x, u2y] = unit(v[others[1]!]![0] - p[0], v[others[1]!]![1] - p[1]);
              const s = 14;
              return `M${r1(p[0] + u1x * s)},${r1(p[1] + u1y * s)} L${r1(p[0] + (u1x + u2x) * s)},${r1(p[1] + (u1y + u2y) * s)} L${r1(p[0] + u2x * s)},${r1(p[1] + u2y * s)}`;
            })()}
          />
        )}
        {f.labels.split("").map((c) => {
          const at = layout.letters[fi]?.[c] ?? outward(f, v[c]!, 20);
          const pi = labelling ? -1 : pairIndex(c);
          const tag = layout.pairTags[fi]?.[c] ?? outward(f, v[c]!, 40);
          return (
            <g key={c} data-vertex={c}>
              <circle
                cx={v[c]![0]}
                cy={v[c]![1]}
                r={selected === c ? 9 : 5}
                className={`gc-vertex${selected === c ? " gc-picked" : ""}`}
                onClick={!labelling && !solving ? () => pickVertex(c) : undefined}
              />
              <text x={at[0]} y={at[1]} className="gc-letter" textAnchor="middle" dominantBaseline="middle">
                {c}
              </text>
              {pi >= 0 && (
                <g data-pair={pi + 1}>
                  <Shape kind={MARK_SHAPES[pi % 3]!} at={tag} r={11} />
                  <text
                    x={tag[0]}
                    y={tag[1]}
                    className="gc-pair-no"
                    textAnchor="middle"
                    dominantBaseline="central"
                  >
                    {pi + 1}
                  </text>
                </g>
              )}
            </g>
          );
        })}
      </g>
    );
  };

  const vertexButton = (c: string) => {
    const pi = pairs.findIndex((p) => p.includes(c));
    return (
      <button
        key={c}
        type="button"
        className={`gc-pick${selected === c ? " on" : ""}`}
        aria-pressed={selected === c}
        aria-label={
          L("gc.part.vertex", { k: c }) + (pi >= 0 ? `, ${L("gc.pair.tag", { i: String(pi + 1) })}` : "")
        }
        disabled={frozen}
        onClick={() => pickVertex(c)}
        data-testid={`gc-vertex-${c}`}
      >
        <MathText text={L("gc.part.vertex", { k: iso(c) })} dir={dir} />
        {pi >= 0 && <span className="gc-tag"> {pi + 1}</span>}
      </button>
    );
  };

  const title = L(labelling ? "gc.title.roles" : "gc.title.pairs");
  const figureSvg = (
    <div className="gc-canvas" dir="ltr" data-testid="gc-canvas">
      <svg
        viewBox={`${layout.vb.x} ${layout.vb.y} ${layout.vb.w} ${layout.vb.h}`}
        role="img"
        aria-label={title}
        preserveAspectRatio="xMidYMid meet"
      >
        {payload.figures.map((f, i) => drawFigure(f, i))}
        {solving &&
          !labelling &&
          solPairs.map(([a, b], i) => {
            const pa = layout.verts[0]?.[a!] ?? layout.verts[1]?.[a!];
            const pb = layout.verts[1]?.[b!] ?? layout.verts[0]?.[b!];
            return pa && pb ? (
              <line key={i} x1={pa[0]} y1={pa[1]} x2={pb[0]} y2={pb[1]} className="gc-link" />
            ) : null;
          })}
      </svg>
    </div>
  );

  const legendEl =
    legend.length > 0 ? (
      <ul className="gc-legend" data-testid="gc-legend">
        {legend.map(({ c, role }) => (
          <li key={c} data-testid={`gc-legend-${c}`}>
            <MathText
              text={L(role === "hypotenuse" ? "gc.legend.hyp" : "gc.legend.leg", { t: iso(c) })}
              dir={dir}
            />
          </li>
        ))}
      </ul>
    ) : null;

  if (solving) {
    return (
      <figure
        className="artifact geometry-construction"
        data-template="geometry-construction"
        lang={lang}
        dir={dir}
      >
        <figcaption className="gc-title">
          <MathText text={title} dir={dir} />
        </figcaption>
        {figureSvg}
        {legendEl}
        <ul className="gc-solution" data-testid="gc-solution">
          {labelling && solHyp ? (
            <li>
              <MathText text={L("gc.solution.hyp", { k: iso(solHyp) })} dir={dir} />
            </li>
          ) : (
            solPairs.map(([a, b], i) => (
              <li key={i} data-testid={`gc-solution-pair-${i + 1}`}>
                <MathText text={L("gc.solution.pair", { a: iso(a!), b: iso(b!) })} dir={dir} />
              </li>
            ))
          )}
        </ul>
      </figure>
    );
  }

  return (
    <figure
      className="artifact geometry-construction"
      data-template="geometry-construction"
      lang={lang}
      dir={dir}
    >
      <figcaption className="gc-title">
        <MathText text={title} dir={dir} />
      </figcaption>
      {figureSvg}
      {legendEl}
      <p role="status" aria-live="polite" className="gc-announce" data-testid="gc-announce">
        <MathText text={announce} dir={dir} />
      </p>
      {labelling ? (
        <>
          <div
            className="gc-parts"
            role="group"
            aria-label={L("gc.title.roles").replace(/\$/g, "")}
            data-testid="gc-sides"
            onKeyDown={(e) => e.key === "Escape" && setSelected(null)}
          >
            {sides.map((s) => {
              const len = fig1.sides[s];
              const name =
                len !== undefined
                  ? L("gc.part.sideLength", { k: s, n: String(len) })
                  : L("gc.part.sideUnknown", { k: s });
              return (
                <button
                  key={s}
                  type="button"
                  className={`gc-pick${selected === s ? " on" : ""}`}
                  aria-pressed={selected === s}
                  aria-label={`${name}, ${roleLabel(roles[s])}`}
                  disabled={frozen}
                  onClick={() => pickSide(s)}
                  data-testid={`gc-side-${s}`}
                >
                  <MathText text={L("gc.part.side", { k: iso(s) })} dir={dir} />
                  <span className="gc-tag" data-testid={`gc-tag-${s}`}>
                    {" "}
                    {roles[s] === "hypotenuse" ? "■ " : roles[s] === "leg" ? "● " : ""}
                    <MathText text={roleLabel(roles[s])} dir={dir} />
                  </span>
                </button>
              );
            })}
          </div>
          <div className="gc-row" role="group" data-testid="gc-roles">
            {(["leg", "hypotenuse"] as const).map((r) => (
              <button
                key={r}
                type="button"
                aria-pressed={selected !== null && roles[selected] === r}
                disabled={frozen || selected === null}
                onClick={() => markSide(r)}
                data-testid={`gc-role-${r}`}
              >
                {r === "hypotenuse" ? "■ " : "● "}
                <MathText text={L(`gc.role.${r}`)} dir={dir} />
              </button>
            ))}
          </div>
        </>
      ) : (
        <>
          <div
            className="gc-parts"
            role="group"
            aria-label={title}
            data-testid="gc-vertices"
            onKeyDown={(e) => e.key === "Escape" && setSelected(null)}
          >
            <div className="gc-vgroup" dir="ltr">
              {fig1.labels.split("").map(vertexButton)}
            </div>
            <div className="gc-vgroup" dir="ltr">
              {(fig2?.labels ?? "").split("").map(vertexButton)}
            </div>
          </div>
          <ol className="gc-pairs" data-testid="gc-pairs">
            {pairs.map(([a, b], i) => (
              <li key={`${a}${b}`} data-testid={`gc-pair-${i + 1}`}>
                <span className="gc-tag">
                  {MARK_SHAPES[i % 3] === "circle" ? "● " : MARK_SHAPES[i % 3] === "square" ? "■ " : "▲ "}
                  <MathText
                    text={L("gc.announce.pair", { i: String(i + 1), a: iso(a), b: iso(b) })}
                    dir={dir}
                  />
                </span>
                <button
                  type="button"
                  disabled={frozen}
                  onClick={() => removePair(i)}
                  data-testid={`gc-remove-${i + 1}`}
                >
                  {L("gc.pair.remove")}
                </button>
              </li>
            ))}
          </ol>
        </>
      )}
      <div className="gc-row">
        <button
          type="button"
          className="primary"
          disabled={!canCheck}
          onClick={() => void check()}
          data-testid="gc-check"
        >
          {L("gc.check")}
        </button>
        <button type="button" disabled={frozen} onClick={reset} data-testid="gc-reset">
          {L("gc.reset")}
        </button>
      </div>
      <p
        role="status"
        aria-live="polite"
        className={`gc-feedback ${verdict ?? ""}`}
        data-testid="gc-feedback"
      >
        {verdict === "correct" ? "✓ " : verdict === "partial" || verdict === "incorrect" ? "✗ " : ""}
        {feedback}
      </p>
      {failed && (
        <p role="alert" className="banner">
          {L("retry")}
        </p>
      )}
    </figure>
  );
}
