import { useState } from "react";
import { PersonaPicker } from "./screens/PersonaPicker";
import { TutorChat } from "./screens/TutorChat";
import { httpApi } from "./api";
import type { StartParams } from "./api";
import type { Lang } from "./rendering/language";

const api = httpApi();

/** Picker first, then the chat. The choice lives in memory only; leaving the chat returns here with nothing kept. */
export function App({ client = api }: { client?: typeof api }) {
  const [lang, setLang] = useState<Lang>("he");
  const [chosen, setChosen] = useState<StartParams | null>(null);
  if (chosen === null) {
    return (
      <PersonaPicker
        api={client}
        lang={lang}
        onLang={setLang}
        onStart={(p) => {
          setLang(p.lang);
          setChosen(p);
        }}
      />
    );
  }
  const { lang: startLang, ...params } = chosen;
  return <TutorChat api={client} initialLang={startLang} params={params} onBack={() => setChosen(null)} />;
}
