// Free try in the chat (matcher spec v0.1, D-G44-01): the lobby, the offer list, string keys plus bank data, RTL and LTR, offline.
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { TutorChat } from "../src/screens/TutorChat";
import { ProviderError } from "../src/api";
import type { FreeTryMsg, TurnPart } from "../src/api";
import { fakeApi } from "./fakeApi";
import he from "../src/i18n/he.json";
import en from "../src/i18n/en.json";

const msg = (m: Partial<FreeTryMsg>): FreeTryMsg => ({
  key: null,
  params: {},
  problem: null,
  offer: [],
  divider: false,
  ...m,
});
const OFFER = [
  { n: 1, skill: "square roots", problem: "Calculate $\\sqrt{49}$." },
  { n: 2, skill: "Pythagorean theorem", problem: "Find $c$ when $a = 3$ and $b = 4$." },
];
const LOBBY = [msg({ key: "freeTryWelcome" }), msg({ key: "freeTryOfferIntro", offer: OFFER })];
const bubbles = (c: HTMLElement) => Array.from(c.querySelectorAll<HTMLElement>(".bubble"));

async function lobby(lang: "he" | "en" = "en", script: (TurnPart[] | Error)[] = [[]]) {
  const api = fakeApi(script);
  api.freeTry = LOBBY;
  const utils = render(<TutorChat api={api} initialLang={lang} />);
  await waitFor(() => expect(utils.container.querySelectorAll(".bubble").length).toBe(2));
  return { api, ...utils };
}

beforeEach(() => {
  localStorage.clear();
  sessionStorage.clear();
});
afterEach(() => vi.restoreAllMocks());

describe("free-try lobby", () => {
  it("starts with the welcome and the offer, never a scripted problem", async () => {
    const { container } = await lobby("en");
    const [welcome, offer] = bubbles(container);
    expect(welcome!.textContent).toContain(en.freeTryWelcome);
    expect(offer!.textContent).toContain(en.freeTryOfferIntro);
    expect(screen.getAllByTestId(/^offer-\d$/)).toHaveLength(2);
    expect(container.textContent).not.toContain("3x + 2");
    expect(screen.getByTestId("scripted-badge")).toBeTruthy(); // the scripted indicator is unchanged (AC-20.2)
  });

  it("renders in Hebrew RTL with the formulas in LTR isolates", async () => {
    const { container } = await lobby("he");
    const [welcome, offer] = bubbles(container);
    expect(welcome!.getAttribute("dir")).toBe("rtl");
    expect(welcome!.textContent).toContain(he.freeTryWelcome);
    const maths = offer!.querySelectorAll(".math");
    expect(maths.length).toBeGreaterThan(0);
    for (const m of Array.from(maths)) expect(m.getAttribute("dir")).toBe("ltr");
    expect(offer!.querySelector("ol")!.className).toBe("offer");
  });

  it("picking an offer row sends its ordinal as the next turn and shows it as the student's message", async () => {
    const user = userEvent.setup();
    const { api, container } = await lobby("en", [
      [{ marker: "free_try", msg: msg({ key: "freeTryAskFirst" }) }],
    ]);
    await user.click(screen.getByTestId("offer-2"));
    await waitFor(() => expect(api.calls).toHaveLength(1));
    expect(api.calls[0]!.text).toMatch(/2/);
    await waitFor(() => expect(container.textContent).toContain(en.freeTryAskFirst));
    expect(bubbles(container).some((b) => b.dataset.role === "student")).toBe(true);
  });

  it("only the latest offer is active", async () => {
    const user = userEvent.setup();
    const second = msg({ key: "freeTryOfferIntro", offer: OFFER });
    const { container } = await lobby("en", [[{ marker: "free_try", msg: second }]]);
    await user.type(screen.getByRole("textbox"), "hello");
    await user.click(container.querySelector("button[type=submit]")!);
    await waitFor(() => expect(container.querySelectorAll("[data-testid=offer]").length).toBe(2));
    const lists = screen.getAllByTestId("offer");
    for (const b of Array.from(lists[0]!.querySelectorAll("button")))
      expect((b as HTMLButtonElement).disabled).toBe(true);
    for (const b of Array.from(lists[1]!.querySelectorAll("button")))
      expect((b as HTMLButtonElement).disabled).toBe(false);
  });
});

describe("free-try replies are string keys plus bank data", () => {
  it("builds the matched problem from the table text, the skill name and the statement", async () => {
    const user = userEvent.setup();
    const intro = msg({
      key: "freeTryMatchedIntro",
      params: { skill_name: "Pythagorean theorem" },
      problem: "Find $c$ when $a = 3$ and $b = 4$.",
    });
    const { container } = await lobby("en", [
      [
        { marker: "free_try", msg: intro },
        { marker: "free_try", msg: msg({ key: "freeTryAskFirst" }) },
      ],
    ]);
    await user.type(screen.getByRole("textbox"), "teach me Pythagoras");
    await user.click(container.querySelector("button[type=submit]")!);
    await waitFor(() => expect(container.textContent).toContain("Here is a problem on Pythagorean theorem:"));
    expect(container.textContent).toContain(en.freeTryAskFirst);
    expect(container.textContent).not.toMatch(/\{skill_name\}|freeTry[A-Z]/); // no raw key or placeholder is ever shown
  });

  it("a check question is the statement alone after the C-9 divider", async () => {
    const user = userEvent.setup();
    const script: TurnPart[] = [
      { marker: "divider" },
      { marker: "free_try", msg: msg({ key: null, problem: "Solve $x + 1 > 3$.", divider: true }) },
    ];
    const { container } = await lobby("en", [script]);
    await user.type(screen.getByRole("textbox"), "x > 3");
    await user.click(container.querySelector("button[type=submit]")!);
    await waitFor(() => expect(screen.getByTestId("check-divider")).toBeTruthy());
    const last = bubbles(container).at(-1)!;
    expect(last.textContent).toContain("Solve");
    expect(last.textContent).not.toMatch(/check|test/i); // the divider is the only cue (wireframe review C-9)
  });

  it("an unknown key shows no invented text", async () => {
    const user = userEvent.setup();
    const { container } = await lobby("en", [
      [{ marker: "free_try", msg: msg({ key: "noSuchKey", problem: "Solve $x = 1$." }) }],
    ]);
    await user.type(screen.getByRole("textbox"), "hi");
    await user.click(container.querySelector("button[type=submit]")!);
    await waitFor(() => expect(container.textContent).toContain("Solve"));
    expect(container.textContent).not.toContain("noSuchKey");
  });
});

describe("offline", () => {
  it("keeps the last offer visible, shows the error banner and writes nothing to storage", async () => {
    const user = userEvent.setup();
    const { container } = await lobby("en", [new ProviderError("network")]);
    await user.click(screen.getByTestId("offer-1"));
    await screen.findByTestId("error-banner");
    expect(screen.getAllByTestId(/^offer-\d$/)).toHaveLength(2); // the offer stays in component memory
    expect(container.textContent).toContain(en.freeTryOfferIntro);
    expect(localStorage.length).toBe(0);
    expect(sessionStorage.length).toBe(0);
  });
});
