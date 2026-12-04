// Typed ASCII math -> TeX for the live preview (ADR-0005 rule 4). Grammar follows the canonical form of the
// ASR spike normalizer (tests/spike/asr/normalizer.py): explicit `*`, `a/b`, `^n`, `sqrt(...)`, `%`, `<=`, `>=`, `!=`,
// `pi`, `alpha`..., `,` between statements. Returns null when the input does not parse (caller shows raw code).

interface Node {
  tex: string;
  wrapped?: boolean; // parenthesised group, so \frac / \sqrt can drop the parens
}

class ParseError extends Error {}

const GREEK = new Set(["alpha", "beta", "gamma", "pi", "theta"]);
const RELOPS = ["<=", ">=", "!=", "=", "<", ">"];
const REL_TEX: Record<string, string> = {
  "<=": "\\le",
  ">=": "\\ge",
  "!=": "\\ne",
  "=": "=",
  "<": "<",
  ">": ">",
};

function tokenize(src: string): string[] {
  const s = src
    .replace(/[−–]/g, "-")
    .replace(/×/g, "*")
    .replace(/÷/g, "/")
    .replace(/≥/g, ">=")
    .replace(/≤/g, "<=");
  const re = /\s*(\d+(?:\.\d+)?|[A-Za-z]+|<=|>=|!=|[-+*/=<>^%(),])/y;
  const out: string[] = [];
  let pos = 0;
  while (pos < s.length) {
    if (/^\s*$/.test(s.slice(pos))) break;
    re.lastIndex = pos;
    const m = re.exec(s);
    if (!m || m[1] === undefined) throw new ParseError("bad token");
    out.push(m[1]);
    pos = re.lastIndex;
  }
  return out;
}

class Parser {
  private i = 0;
  constructor(private readonly t: string[]) {}
  private peek(): string | undefined {
    return this.t[this.i];
  }
  private next(): string {
    const v = this.t[this.i++];
    if (v === undefined) throw new ParseError("eof");
    return v;
  }
  private eat(v: string): boolean {
    if (this.peek() === v) {
      this.i++;
      return true;
    }
    return false;
  }

  statements(): string {
    const parts = [this.relation()];
    while (this.eat(",")) parts.push(this.relation());
    if (this.i < this.t.length) throw new ParseError("trailing");
    return parts.join(",\\ ");
  }

  private relation(): string {
    let out = this.sum().tex;
    for (;;) {
      const p = this.peek();
      if (p !== undefined && RELOPS.includes(p)) {
        this.i++;
        out += ` ${REL_TEX[p]} ${this.sum().tex}`;
      } else return out;
    }
  }

  private sum(): Node {
    let n = this.term();
    for (;;) {
      const p = this.peek();
      if (p === "+" || p === "-") {
        this.i++;
        n = { tex: `${n.tex} ${p} ${this.term().tex}` };
      } else return n;
    }
  }

  private startsFactor(p: string | undefined): boolean {
    return p !== undefined && (/^[\dA-Za-z]/.test(p) || p === "(");
  }

  private term(): Node {
    let n = this.unary();
    for (;;) {
      const p = this.peek();
      if (p === "*") {
        this.i++;
        n = { tex: `${n.tex} \\cdot ${this.unary().tex}` };
      } else if (p === "/") {
        this.i++;
        const d = this.power();
        n = { tex: `\\frac{${strip(n)}}{${strip(d)}}` };
      } else if (this.startsFactor(p)) {
        n = { tex: `${n.tex}${this.power().tex}` }; // implicit multiplication: 2x, 3(x+1)
      } else return n;
    }
  }

  private unary(): Node {
    if (this.eat("-")) return { tex: `-${this.unary().tex}` };
    if (this.eat("+")) return this.unary();
    return this.power();
  }

  private power(): Node {
    const base = this.atom();
    if (this.eat("^")) {
      const neg = this.eat("-");
      const e = this.atom();
      return { tex: `${base.tex}^{${neg ? "-" : ""}${strip(e)}}` };
    }
    return base;
  }

  private atom(): Node {
    const t = this.next();
    if (/^\d/.test(t)) return { tex: this.percent(t) };
    if (t === "(") {
      const inner = this.sum();
      if (!this.eat(")")) throw new ParseError("paren");
      return { tex: `\\left(${inner.tex}\\right)`, wrapped: true };
    }
    if (/^[A-Za-z]+$/.test(t)) {
      const w = t.toLowerCase();
      if (w === "sqrt") {
        if (!this.eat("(")) throw new ParseError("sqrt");
        const inner = this.sum();
        if (!this.eat(")")) throw new ParseError("paren");
        return { tex: `\\sqrt{${inner.tex}}` };
      }
      if (w === "deg") return { tex: "^{\\circ}" };
      if (GREEK.has(w)) return { tex: `\\${w}` };
      if (t.length === 1) return { tex: t };
      // unknown multi-letter run: treat as a product of single-letter variables (xy -> x y)
      return { tex: t.split("").join(" ") };
    }
    throw new ParseError("atom");
  }

  private percent(n: string): string {
    if (this.eat("%")) return `${n}\\%`;
    return n;
  }
}

function strip(n: Node): string {
  if (n.wrapped) return n.tex.replace(/^\\left\(/, "").replace(/\\right\)$/, "");
  return n.tex;
}

export function asciiToTex(src: string): string | null {
  if (src.trim() === "") return null;
  try {
    return new Parser(tokenize(src)).statements();
  } catch (e) {
    if (e instanceof ParseError) return null;
    throw e;
  }
}
