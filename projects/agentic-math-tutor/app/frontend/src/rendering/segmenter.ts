// Message segmenter (ADR-0005, option A). Pure function, no DOM, no KaTeX.
// Tutor output contract (ADR-0002): math only inside $...$ (inline) or $$...$$ (display); everything else is text.
// `\$` is a literal dollar sign in text. An unterminated math span (streaming) becomes an `open` tail.

export type Segment =
  | { kind: "text"; text: string }
  | { kind: "math"; tex: string; display: boolean }
  | { kind: "open"; raw: string };

function findClose(src: string, from: number, display: boolean): number {
  let j = from;
  while (j < src.length) {
    const c = src[j];
    if (c === "\\") {
      j += 2; // an escaped char (including `\$`) never closes the span
      continue;
    }
    if (c === "$") {
      if (!display) return j;
      if (src[j + 1] === "$") return j;
    }
    j += 1;
  }
  return -1;
}

export function segment(src: string): Segment[] {
  const out: Segment[] = [];
  let buf = "";
  const flush = () => {
    if (buf) out.push({ kind: "text", text: buf });
    buf = "";
  };
  let i = 0;
  while (i < src.length) {
    const c = src[i];
    if (c === "\\" && src[i + 1] === "$") {
      buf += "$";
      i += 2;
      continue;
    }
    if (c !== "$") {
      buf += c;
      i += 1;
      continue;
    }
    const display = src[i + 1] === "$";
    const open = display ? 2 : 1;
    const close = findClose(src, i + open, display);
    if (close === -1) {
      flush();
      out.push({ kind: "open", raw: src.slice(i) });
      return out;
    }
    const tex = src.slice(i + open, close);
    if (tex.trim() === "") {
      buf += src.slice(i, close + open); // empty math is just text
    } else {
      flush();
      out.push({ kind: "math", tex: tex.trim(), display });
    }
    i = close + open;
  }
  flush();
  return out;
}

/** Letters outside math, used by the student language rule. */
export function textOutsideMath(src: string): string {
  return segment(src)
    .map((s) => (s.kind === "text" ? s.text : ""))
    .join("");
}
