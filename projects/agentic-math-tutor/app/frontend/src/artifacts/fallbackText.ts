// The text description that replaces an artifact that failed to render (AC-20.4). Built from the payload the client already
// holds (it carries no answer key) and the string table; math terms come from the glossary, never typed here (ADR-0005).
import { t } from "../i18n";
import type { ArtifactPayload } from "../api";
import type { Lang } from "../rendering/language";

const num = (n: number) => `$${n}$`; // a math span: isolated LTR inside Hebrew text

export interface FallbackText {
  lead: string; // "The figure cannot be shown. Here is the task in words:"
  body: string; // the task description (may hold $..$ spans)
  options: string[]; // quiz choices, when there are any
}

export function describeArtifact(p: ArtifactPayload, lang: Lang): FallbackText {
  const lead = t("artifactFailed", lang);
  switch (p.template_id) {
    case "quick-quiz":
      return { lead, body: p.stem, options: (p.options ?? []).map((o) => o.label) };
    case "number-line":
      return {
        lead,
        body: t("artifactFallbackNumberLine", lang, {
          lo: num(p.range[0]),
          hi: num(p.range[1]),
          var: `$${p.variable}$`,
        }),
        options: [],
      };
    case "function-grapher":
      return { lead, body: t("artifactFallbackGrapher", lang), options: [] };
    case "equation-balancer":
      return {
        lead,
        body: t("artifactFallbackBalancer", lang, {
          vars: (p.variables?.length ? p.variables : ["x", "y"]).map((v) => `$${v}$`).join(", "),
        }),
        options: [],
      };
    case "geometry-construction":
      return {
        lead,
        body: t(
          p.figure_mode === "mark_corresponding_parts"
            ? "artifactFallbackGeometryPairs"
            : "artifactFallbackGeometryRoles",
          lang,
        ),
        options: [],
      };
  }
}
