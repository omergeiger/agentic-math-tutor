"""Build the demo walkthrough deck (.pptx) from the screenshots. Run with the scratch venv (python-pptx, Pillow)."""
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

HERE = Path(__file__).parent
SHOTS = HERE / "shots"
NAVY = RGBColor(0x1F, 0x2D, 0x4D)
BLUE = RGBColor(0x1E, 0x4F, 0xA3)
GREY = RGBColor(0x5F, 0x67, 0x73)
LIGHT = RGBColor(0xEE, 0xF2, 0xF8)
AMBER = RGBColor(0xB4, 0x5F, 0x06)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "Arial"

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]


def text(slide, x, y, w, h, paras, size=16, color=NAVY, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    for i, p in enumerate(paras if isinstance(paras, list) else [paras]):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.alignment = align
        bullet = isinstance(p, str) and p.startswith("- ")
        sub = isinstance(p, str) and p.startswith("  - ")
        s = p[4:] if sub else p[2:] if bullet else p
        run = para.add_run()
        run.text = ("•  " if bullet else "–  " if sub else "") + s
        f = run.font
        f.name, f.size, f.bold, f.color.rgb = FONT, Pt(size - (2 if sub else 0)), bold, color
        if sub:
            para.level = 1
        para.space_after = Pt(7)
    return tb


def header(slide, title, kicker=None):
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, Inches(0.12))
    bar.fill.solid(); bar.fill.fore_color.rgb = BLUE; bar.line.fill.background()
    if kicker:
        text(slide, 0.5, 0.28, 12.3, 0.35, kicker, size=12, color=BLUE, bold=True)
    text(slide, 0.5, 0.55 if kicker else 0.35, 12.3, 0.7, title, size=28, bold=True)


def image(slide, name, x, y, w, h, caption=None):
    path = SHOTS / f"{name}.png"
    iw, ih = Image.open(path).size
    scale = min(w / iw, h / ih)
    dw, dh = iw * scale, ih * scale
    dx, dy = x + (w - dw) / 2, y + (h - dh) / 2
    pic = slide.shapes.add_picture(str(path), Inches(dx), Inches(dy), Inches(dw), Inches(dh))
    pic.line.color.rgb = RGBColor(0xC9, 0xD1, 0xDC)
    pic.line.width = Pt(0.75)
    if caption:
        text(slide, x, dy + dh + 0.05, w, 0.4, caption, size=11, color=GREY, align=PP_ALIGN.CENTER)


def notes(slide, s):
    slide.notes_slide.notes_text_frame.text = s


def slide_text_image(title, bullets, img, caption=None, kicker=None, note=None):
    s = prs.slides.add_slide(BLANK)
    header(s, title, kicker)
    text(s, 0.5, 1.45, 4.3, 5.6, bullets, size=17)
    image(s, img, 5.05, 1.4, 7.8, 5.4, caption)
    if note:
        notes(s, note)
    return s


def slide_two_images(title, bullets, left, right, kicker=None, note=None):
    s = prs.slides.add_slide(BLANK)
    header(s, title, kicker)
    text(s, 0.5, 1.35, 12.3, 1.3, bullets, size=15)
    image(s, left[0], 0.5, 2.75, 6.05, 3.95, left[1])
    image(s, right[0], 6.78, 2.75, 6.05, 3.95, right[1])
    if note:
        notes(s, note)
    return s


def slide_text(title, cols, kicker=None, note=None):
    s = prs.slides.add_slide(BLANK)
    header(s, title, kicker)
    n = len(cols)
    w = (12.3 - 0.4 * (n - 1)) / n
    for i, (head, body) in enumerate(cols):
        x = 0.5 + i * (w + 0.4)
        box = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(1.45), Inches(w), Inches(5.4))
        box.adjustments[0] = 0.04
        box.fill.solid(); box.fill.fore_color.rgb = LIGHT; box.line.fill.background()
        text(s, x + 0.3, 1.65, w - 0.6, 0.5, head, size=20, bold=True, color=BLUE)
        text(s, x + 0.3, 2.3, w - 0.6, 4.5, body, size=17)
    if note:
        notes(s, note)
    return s


# 1. Title
s = prs.slides.add_slide(BLANK)
bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(5.2), prs.slide_height)
bg.fill.solid(); bg.fill.fore_color.rgb = NAVY; bg.line.fill.background()
text(s, 0.5, 2.0, 4.4, 1.6, "Agentic Math Tutor", size=36, bold=True, color=WHITE)
text(s, 0.5, 3.3, 4.4, 1.0, "Demo walkthrough: common flows, screens and current limits", size=18, color=WHITE)
text(s, 0.5, 5.6, 4.4, 1.2, ["Build after loop cycle 62 (Deploy phase done)", "5 December 2026 · mock provider · synthetic data only"], size=12, color=RGBColor(0xC9, 0xD6, 0xEE))
image(s, "12_p01_correct_check", 5.6, 1.0, 7.3, 5.5, "A grade 7 student (persona P01) after a correct answer, with the follow-up check question")
notes(s, "Technical walkthrough for the project owner. Every screenshot is from the real built app (make demo, mock provider) captured with Playwright at 1280x720, except the function grapher and equation balancer, which only appear through the QA test servers (slide 14).")

# 2. What it is
slide_text("What it is", [
    ("The product", ["- Adaptive chat tutor for Israeli middle school math, grades 7-9 (MVP: grade 8)", "- Hebrew first (right to left), English too", "- Guides with questions; does not hand out answers", "- Built for a demo to a school's math staff"]),
    ("This build", ["- Phases done: PRD, Architecture, Build, QA, Deploy", "- 14 synthetic personas with scripted sessions", "- Mock provider only: replies are written in advance", "- Runs on one laptop, offline, nothing saved"]),
    ("Built by", ["- An autonomous agent team (6 roles) in 62 loop cycles", "- Human gates: PRD and Architecture approval, Q&A via human_directives.md", "- Release gate PASS; 767 tests in make check; browser e2e per slice"]),
], kicker="Overview")

# 3. Architecture
slide_text("Architecture at a glance", [
    ("Frontend", ["- React + TypeScript (Vite), Heebo font", "- KaTeX math, always inside LTR isolates in RTL text", "- Server-sent events for streamed tutor turns", "- String tables he.json / en.json; math terms only via {term:id}"]),
    ("Backend", ["- Python, FastAPI + Uvicorn (package amt)", "- Tutor engine: escalation ladder, signals, misconception detection", "- Mock LLM provider behind an interface (ADR-0002)", "- Answer checking with SymPy; artifact builders per tool"]),
    ("Data and guardrails", ["- Curriculum v0.9 as YAML: glossary, skill map, problem bank, ladder config, personas", "- Loopback only (127.0.0.1), refuses other hosts (ADR-0008)", "- In-memory sessions, deleted on end (ADR-0003)", "- OpenTelemetry to local console/file, content capture off"]),
], kicker="Overview", note="11 ADRs in docs/adr. ADR-0010 (LLM data handling) gates any real model call; the Console retention check was confirmed on 2026-12-05, but `live` is still refused because no live provider is implemented.")

# 4. Running it
slide_text_image("Running the demo", [
    "- One-time: make setup (uv and npm installs)",
    "- Start: make demo in projects/agentic-math-tutor",
    "- Open http://127.0.0.1:8000",
    "- Forced AMT_PROVIDER=mock; live refuses to start",
    "- Offline: fonts, math and assets are bundled",
    "- Ctrl-C stops it; every session disappears",
], "01_picker_he", "First screen: persona picker in Hebrew", kicker="Getting started",
    note="deploy/RUNBOOK.md is the presenter guide (projector tips, Wi-Fi off run, troubleshooting). The human steps in it were accepted as documented on 2026-12-05.")

# 5. Picker
slide_two_images("Persona picker", [
    "- 14 synthetic students (P01-P14), each with grade, track, language and a scripted session; all marked Simulated",
    "- Free try at the bottom: choose grade, track and language (no free-text identity)",
], ("03_picker_en", "English UI"), ("02_picker_he_bottom", "Free try block (Hebrew)"), kicker="Getting started")

# 6. Chat anatomy
slide_text_image("The chat screen", [
    "- Header: grade and track, Scripted demo mode badge, language switch, Teacher view, End conversation",
    "- AI disclosure banner on every session",
    "- Hebrew bubbles right to left; math stays left to right",
    "- One problem at a time; answers typed in the composer",
], "10_p01_open", "Session start for P01 (grade 7, Hebrew)", kicker="Core experience")

# 7. Ladder
s = prs.slides.add_slide(BLANK)
header(s, "The help ladder", "Core experience")
steps = [("1", "Guiding questions", "Questions that point to the idea; no answer"),
         ("2", "Step by step", "One step per turn, still no final answer"),
         ("3", "Easier question", "A stepping-stone problem on the same idea"),
         ("4", "Full solution", "Worked solution, then a check question")]
for i, (n, head, body) in enumerate(steps):
    x = 0.5 + i * 3.15
    b = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(1.6), Inches(2.8), Inches(2.0))
    b.adjustments[0] = 0.08
    b.fill.solid(); b.fill.fore_color.rgb = LIGHT if i < 3 else RGBColor(0xFD, 0xF0, 0xE1); b.line.fill.background()
    text(s, x + 0.2, 1.7, 2.4, 0.5, f"Level {n}", size=12, bold=True, color=BLUE if i < 3 else AMBER)
    text(s, x + 0.2, 2.05, 2.4, 0.5, head, size=18, bold=True)
    text(s, x + 0.2, 2.6, 2.4, 1.0, body, size=13, color=GREY)
    if i < 3:
        a = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x + 2.83), Inches(2.45), Inches(0.3), Inches(0.3))
        a.fill.solid(); a.fill.fore_color.rgb = BLUE; a.line.fill.background()
text(s, 0.5, 3.95, 6.0, 0.4, "Moves up on signals", size=16, bold=True, color=BLUE)
text(s, 0.5, 4.4, 6.0, 2.8, ["- Repeated wrong answers on the same step", "- A long pause", "- Short or negative replies (\"don't know\")", "- An explicit help request"], size=14)
text(s, 6.9, 3.95, 6.0, 0.4, "Moves down and checks", size=16, bold=True, color=BLUE)
text(s, 6.9, 4.4, 6.0, 2.8, ["- A correct step moves back toward less help", "- Every success and every full solution is followed by a check question", "- Worked-example mode: students who ask for examples see a solved one first", "- Labels never name the level or call the student weak"], size=14)
notes(s, "Rules live in curriculum/v0.9/ladder-config.yaml and the loop-plugin escalation-ladder skill. Thresholds are design defaults, flagged in the teacher view as 'indicator, design defaults'.")

# 8. Flow 1
slide_two_images("Flow 1: a quick misconception, then success", [
    "- P01 answers 17 for x + 5 = 12 (moved the 5 without changing its sign); the tutor asks her to check by substitution",
    "- She corrects to 7; the tutor confirms and gives a check question under the divider \"עוד שאלה בנושא\"",
], ("11_p01_wrong", "Wrong answer: check by substitution"), ("12_p01_correct_check", "Correct, then the check question"), kicker="Flows")

# 9-10. Flow 2
slide_two_images("Flow 2: climbing the ladder (1 of 2)", [
    "- P05 (grade 8, English UI) solves -2x > 6 and forgets to flip the sign: x > -3",
    "- Level 1: test a value; the number line tool opens. Still wrong: level 2, one step per turn",
], ("21_p05_t1", "Level 1: guiding question plus the number line"), ("24_p05_t4", "Level 2: step by step"), kicker="Flows")
slide_two_images("Flow 2: climbing the ladder (2 of 2)", [
    "- Level 3: an easier question on the same idea (is -1 < -3?); he fails it, so the tutor returns to the step",
    "- Level 4: full solution with the solved ray on the number line, then a check question he solves (x ≥ 4)",
], ("26_p05_t6", "Level 3: easier stepping-stone question"), ("28_p05_t8", "Level 4: full solution, then the check"), kicker="Flows",
    note="P05 is the richest script: 9 turns, every ladder level, one misconception (MC-no-flip-on-negative-multiply), number line at levels 1 and 4.")

# 11. Worked examples
slide_two_images("Flow 3: worked-example mode", [
    "- P07 says she learns best from a solved example; the tutor switches to worked-example mode",
    "- Pattern: solved example, then a similar problem to try; a correct follow-up brings the next example",
], ("41_p07_worked", "Preference stated: solved example first"), ("42_p07_followup", "Follow-up solved, next example"), kicker="Flows")

# 12. Quick quiz
slide_two_images("Flow 4: quick quiz", [
    "- P08 (grade 8, basic track) also asks for examples; follow-ups come as a multiple-choice quiz",
    "- A wrong choice gets neutral feedback (\"עדיין לא\", not yet) and the ladder continues",
], ("50_p08_worked", "Worked example, then a quiz"), ("51_p08_quiz", "Wrong choice: neutral feedback"), kicker="Flows")

# 13. Tools in demo
slide_two_images("Interactive tools in the demo", [
    "- Number line (P05): open or closed circle and direction; the answer is posted as structured data, not text",
    "- Geometry construction (P03, Pythagoras): label each side as leg or hypotenuse; the figure is never mirrored in RTL",
], ("90_tool_numberline", "Number line"), ("91_tool_geometry", "Geometry construction"), kicker="Interactive tools")

# 14. Tools via harness
slide_two_images("Built but not yet in a scenario", [
    "- Function grapher and equation balancer are implemented and tested, but no persona script attaches them yet",
    "- Shown here through the QA test servers, which swap P05's first tool for these builders",
], ("92_tool_grapher", "Function grapher (coordinate plane)"), ("93_tool_balancer", "Equation balancer (system of equations)"), kicker="Interactive tools",
    note="Launchers: tests/e2e/slice13_function_grapher_server.py and slice14_equation_balancer_server.py. Wiring them into P11-P13 scripts is a small follow-up.")

# 15. Teacher view
slide_two_images("Teacher view", [
    "- Side panel from the chat header: per-skill summary, detected misconceptions, and the teaching path in event order",
    "- Built from logged events only (codes and fields, never message text); status is an indicator with design-default thresholds",
], ("35_tv_top", "Summary and misconceptions"), ("36_tv_bottom", "Teaching path (escalations, stepping stones, checks)"), kicker="Teachers")

# 16. Free try
slide_two_images("Free try", [
    "- The student can name a topic or paste a problem; a deterministic matcher maps it to the problem bank and offers 3 problems",
    "- On the mock provider it cannot tutor arbitrary input: a typed problem while one is open gets \"finish this one first\"",
], ("70_free_open", "Lobby: three suggested problems"), ("72_free_problem", "Topic request, then a typed problem"), kicker="Students")

# 17. Ending and privacy
slide_two_images("Ending a session and privacy", [
    "- End conversation asks for confirmation, then deletes the session; the screen says nothing was saved",
    "- No persistence, loopback only, no message content in logs or telemetry; synthetic personas only",
], ("80_end_confirm", "Confirmation"), ("81_ended", "Session deleted"), kicker="Privacy")

# 18. Limits
slide_text("Current limits", [
    ("Tutoring", ["- Scripted mock: persona replies follow turn order, not what the student typed", "- No live model yet: needs a live provider plus the ADR-0010 gate", "- Grapher and balancer not wired to a scenario", "- Voice input deferred to the next release"]),
    ("Content", ["- Hebrew strings mostly unreviewed by a person", "- AI review done (90 findings, 8 must-fix); 5 must-fix applied, rest awaits triage", "- Glossary: 0 of 187 terms verified by a teacher"]),
    ("Engineering", ["- CI authored but not installed in the repo", "- Teacher view clipped at 360 px (D-G44-09)", "- Mastery-driven skill change (AC-06.3) absent"]),
], kicker="Honest status")

# 19. Next
slide_text("Decisions and next steps", [
    ("Before real students", ["- Triage the Hebrew review; teacher check of the glossary", "- Q-TEL-1: allow on-disk pseudonymous per-session telemetry?", "- Implement a live provider behind the ADR-0010 gate"]),
    ("Engineering", ["- Install CI and Dependabot from deploy/ci/", "- Wire grapher and balancer into P11-P13", "- Fix the 360 px teacher view"]),
    ("Later", ["- Hebrew deck for educators", "- Voice (ASR spike first)", "- OQ-32: free try under repeated answer-seeking"]),
], kicker="What's next")

out = HERE / "agentic-math-tutor-demo-walkthrough.pptx"
prs.save(out)
print(out, out.stat().st_size // 1024, "KB", len(prs.slides), "slides")
