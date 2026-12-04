// Live KaTeX preview of the math found in the typed input (ADR-0005 rule 4); raw code when it does not parse.
import { MathText } from "./MathText";
import { analyzeTyped } from "../rendering/typedInput";
import type { Dir, Lang } from "../rendering/language";

export function FormulaPreview({
  value,
  lang,
  dir,
  label,
}: {
  value: string;
  lang: Lang;
  dir: Dir;
  label: string;
}) {
  const parts = analyzeTyped(value).filter((p) => p.kind !== "text");
  return (
    <div className="preview" lang={lang} dir={dir} aria-label={label} data-testid="preview">
      {parts.map((p, i) =>
        p.kind === "math" ? (
          <MathText key={i} text={`$${p.tex}$`} dir={dir} className="preview-item" />
        ) : (
          <code key={i} dir="ltr" className="math-fallback preview-item">
            {p.kind === "raw" ? p.raw : ""}
          </code>
        ),
      )}
    </div>
  );
}
