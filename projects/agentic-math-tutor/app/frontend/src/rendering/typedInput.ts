// Typed student input: find the math runs inside mixed Hebrew/English text and convert them with asciiToTex
// (ADR-0005 rule 4). Used by the live preview and when a message is sent, so both show the same thing.
import { asciiToTex } from "./asciiToTex";

export type TypedPart =
  { kind: "text"; text: string } | { kind: "math"; tex: string; raw: string } | { kind: "raw"; raw: string }; // looks like math but does not parse: shown as <code dir="ltr">, never blocks sending

const WORDS_OK = new Set(["sqrt", "pi", "alpha", "beta", "gamma", "theta", "deg"]);
const HEBREW = /[֐-׿]/;

function isMathChunk(chunk: string): boolean {
  if (HEBREW.test(chunk)) return false;
  if (!/^[\dA-Za-z.+\-*/=<>^%(),!≤≥×÷−–]+$/.test(chunk)) return false;
  const words = chunk.match(/[A-Za-z]+/g) ?? [];
  return words.every((w) => w.length === 1 || WORDS_OK.has(w.toLowerCase()) || /^\d+[A-Za-z]$/.test(w));
}

function hasMathSignal(group: string): boolean {
  return /[\d=<>^*/+%]|sqrt|\(.*\)/i.test(group) || /\s-\s?\S|^-\S/.test(group);
}

interface Atom {
  text: string;
  kind: "ws" | "chunk";
}

function atoms(src: string): Atom[] {
  const out: Atom[] = [];
  for (const m of src.matchAll(/\s+|[^\s]+/g)) {
    const text = m[0];
    if (/^\s+$/.test(text)) {
      out.push({ text, kind: "ws" });
      continue;
    }
    // split a whitespace-free chunk at Hebrew runs; a hyphen glued to a Hebrew word ("ב-2") is a prefix connector
    let rest = text;
    while (rest.length > 0) {
      const heb = /^[֐-׿]+-?/.exec(rest);
      if (heb) {
        out.push({ text: heb[0], kind: "chunk" });
        rest = rest.slice(heb[0].length);
        continue;
      }
      const non = /^[^֐-׿]+/.exec(rest);
      const piece = non ? non[0] : rest.slice(0, 1);
      out.push({ text: piece, kind: "chunk" });
      rest = rest.slice(piece.length);
    }
  }
  return out;
}

export function analyzeTyped(src: string): TypedPart[] {
  const parts: TypedPart[] = [];
  const pushText = (t: string) => {
    if (!t) return;
    const last = parts[parts.length - 1];
    if (last && last.kind === "text") last.text += t;
    else parts.push({ kind: "text", text: t });
  };
  const list = atoms(src);
  let i = 0;
  while (i < list.length) {
    const a = list[i]!;
    if (a.kind === "chunk" && isMathChunk(a.text)) {
      // extend over following whitespace + math chunks
      let end = i;
      let j = i + 1;
      while (j < list.length) {
        const w = list[j]!;
        const n = list[j + 1];
        if (w.kind === "ws" && n && n.kind === "chunk" && isMathChunk(n.text)) {
          end = j + 1;
          j += 2;
        } else break;
      }
      let group = list
        .slice(i, end + 1)
        .map((x) => x.text)
        .join("");
      const trail = /[.,;:?!]+$/.exec(group);
      let trailing = "";
      if (trail) {
        trailing = trail[0];
        group = group.slice(0, -trailing.length);
      }
      if (group !== "" && hasMathSignal(group)) {
        const tex = asciiToTex(group);
        parts.push(tex === null ? { kind: "raw", raw: group } : { kind: "math", tex, raw: group });
      } else {
        pushText(group);
      }
      pushText(trailing);
      i = end + 1;
    } else {
      pushText(a.text);
      i += 1;
    }
  }
  return parts;
}

const escapeDollar = (t: string) => t.replace(/\$/g, "\\$");

/** The message string sent and shown: parsed math in `$...$`, everything else as text. */
export function typedToMessage(src: string): string {
  return analyzeTyped(src)
    .map((p) => {
      if (p.kind === "math") return `$${p.tex}$`;
      if (p.kind === "raw") return escapeDollar(p.raw);
      return escapeDollar(p.text);
    })
    .join("");
}
