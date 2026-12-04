// Dev-only page used by the Playwright geometry spike (R-1). Not an entry of `vite build`.
import { createRoot } from "react-dom/client";
import "../styles/fonts";
import fixtures from "../../../../tests/fixtures/rendering/fixtures.json";
import { MathText } from "../components/MathText";
import { dirOf } from "../rendering/language";
import type { Lang } from "../rendering/language";
import { resolveTerms } from "../i18n/resolve";

interface Fixture {
  id: string;
  lang: Lang;
  text: string;
}

function Page() {
  return (
    <main className="messages-inner" style={{ padding: 16 }}>
      {(fixtures as Fixture[]).map((f) => {
        const dir = dirOf(f.lang);
        return (
          <div key={f.id} className="bubble tutor" data-fixture={f.id} lang={f.lang} dir={dir}>
            <MathText text={resolveTerms(f.text, f.lang)} dir={dir} className="math-text" />
          </div>
        );
      })}
    </main>
  );
}
createRoot(document.getElementById("root")!).render(<Page />);
