import type { SessionInfo, TurnPart, TutorApi } from "../src/api";
import type { Lang } from "../src/rendering/language";

export interface FakeApi extends TutorApi {
  calls: { text: string; lang: Lang }[];
  ended: string[];
  created: number;
  script: (TurnPart[] | Error)[]; // one entry per turn; an Error rejects the turn
  gate?: Promise<void>; // when set, the stream waits for it after the first token
}

export function fakeApi(script: (TurnPart[] | Error)[] = [["הנה ", "תשובה"]]): FakeApi {
  const api: FakeApi = {
    calls: [],
    ended: [],
    created: 0,
    script,
    async createSession(p) {
      api.created += 1;
      const info: SessionInfo = {
        sessionId: `s${api.created}`,
        grade: p.grade,
        track: p.track,
        lang: p.lang,
        scripted: true,
        opening: p.lang === "he" ? "פתרו את $3x + 2 > 11$" : "Solve $3x + 2 > 11$",
      };
      return info;
    },
    async *streamTurn(_id, text, lang): AsyncGenerator<TurnPart> {
      api.calls.push({ text, lang });
      const step = api.script[Math.min(api.calls.length - 1, api.script.length - 1)]!;
      if (step instanceof Error) throw step;
      for (const [i, tok] of step.entries()) {
        yield tok;
        if (i === 0 && api.gate) await api.gate;
      }
    },
    async endSession(id) {
      api.ended.push(id);
    },
  };
  return api;
}
