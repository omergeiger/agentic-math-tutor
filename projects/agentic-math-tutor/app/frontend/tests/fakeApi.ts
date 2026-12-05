import type { BalancerOutcome } from "../src/artifacts/EquationBalancer";
import type { QuizResult } from "../src/artifacts/QuickQuiz";
import type {
  AnswerResult,
  ArtifactSubmission,
  FreeTryMsg,
  PickerData,
  SessionInfo,
  TeacherView,
  TurnPart,
  TutorApi,
} from "../src/api";
import type { Lang } from "../src/rendering/language";

export interface FakeApi extends TutorApi {
  calls: { text: string; lang: Lang }[];
  ended: string[];
  created: number;
  created_params: Parameters<TutorApi["createSession"]>[0][];
  picker: PickerData;
  script: (TurnPart[] | Error)[]; // one entry per turn; an Error rejects the turn
  answers: ArtifactSubmission[];
  answerResult: QuizResult | AnswerResult | Error;
  balancerOutcome: BalancerOutcome | Error;
  teacherView: TeacherView | Error;
  teacherViewCalls: { sessionId: string; lang: Lang }[];
  gate?: Promise<void>; // when set, the stream waits for it after the first token
  freeTry?: FreeTryMsg[]; // when set, createSession returns a free-try lobby instead of a scripted opening
}

export function fakeApi(script: (TurnPart[] | Error)[] = [["הנה ", "תשובה"]]): FakeApi {
  const api: FakeApi = {
    calls: [],
    ended: [],
    answers: [],
    answerResult: "correct",
    balancerOutcome: { result: "correct", applied: true, line: { n: 3, text: "8x = 24" }, locked: false },
    teacherView: {
      header: {
        status: "in_progress",
        persona: null,
        grade: 8,
        track: "standard",
        lang: "he",
        curriculum_version: "0.9",
        ladder_version: "0.9",
        worked_example_badge: false,
      },
      notice: "inProgressNoProblem",
    },
    teacherViewCalls: [],
    created: 0,
    created_params: [],
    picker: {
      personas: [
        { id: "P05", label: "Omar", grade: 8, track: "standard", lang: "en" },
        { id: "P03", label: "Lior", grade: 8, track: "standard", lang: "he" },
        { id: "P01", label: "Maya", grade: 7, track: "basic", lang: "he" },
      ],
      options: { grades: [7, 8, 9], tracks: ["basic", "standard", "advanced"], languages: ["he", "en"] },
      scripted: true,
    },
    script,
    async getPicker() {
      return api.picker;
    },
    async createSession(p) {
      api.created += 1;
      api.created_params.push(p);
      const info: SessionInfo = {
        sessionId: `s${api.created}`,
        grade: p.grade,
        track: p.track,
        lang: p.lang,
        scripted: true,
        opening: api.freeTry ? "" : p.lang === "he" ? "פתרו את $3x + 2 > 11$" : "Solve $3x + 2 > 11$",
        ...(api.freeTry ? { freeTry: api.freeTry } : {}),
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
    async answerArtifact(_id, s) {
      api.answers.push(s);
      if (api.answerResult instanceof Error) throw api.answerResult;
      return api.answerResult;
    },
    async answerBalancer(_id, s) {
      api.answers.push(s);
      if (api.balancerOutcome instanceof Error) throw api.balancerOutcome;
      return api.balancerOutcome;
    },
    async getTeacherView(sessionId, lang) {
      api.teacherViewCalls.push({ sessionId, lang });
      if (api.teacherView instanceof Error) throw api.teacherView;
      return api.teacherView;
    },
  };
  return api;
}
