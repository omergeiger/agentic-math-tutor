# Agentic Math Tutor — Brainstorm Summary

As of 2026-11-28 · Omer Geiger · Living version: https://claude.ai/artifact/Pe2xponS1QXStYTKo4oBim

## Overview

The Agentic Math Tutor is a conversational, adaptive math tutor for Israeli middle-school students (grades 7–9), aligned with the Ministry of Education curriculum and working in Hebrew and English. This document captures the brainstorm decisions that feed the PRD step of the Adaptable Agent Team lifecycle (PRD → architecture → QA → deployment).

- **Primary user (MVP):** a typical student in grades 7–9 in the Israeli formal education system.
- **Demo audience:** the math teaching staff of a local school, one teacher or a group, as a first proof of concept before a wider public release.
- **What the demo must prove:** curriculum fit, correct Hebrew math terminology and sound teaching, more than flashy features.
- **Later users:** educators and strategy builders, through specification and content-generation tools (post-MVP).

## Scope

The MVP is a responsive web app for students, with Hebrew and English, a teacher view, and adaptivity per student and per ability track.

| Area | MVP | Next iteration | Later |
| --- | --- | --- | --- |
| Languages | Hebrew, English | Arabic | — |
| Platform | Responsive web; mobile web if near-free | — | Native apps only if justified |
| Input modes | Typed chat; push-to-talk voice | Live voice conversation (nice-to-have, team may defer) | — |
| Users | Students; teacher view of sessions | — | Educator and strategy-builder tools for specs and content |
| Adaptivity | Individual student + level/track | Cohort and general-pool learning switched on | — |

## Core experience

The interface is a ChatGPT-like chat where the student talks with the tutor. The tutor can add interactive learning artifacts to the conversation when it sees fit.

- **Typed chat:** the main mode, with correct mixed-direction rendering (Hebrew right-to-left text around left-to-right formulas).
- **Push-to-talk voice:** in the MVP. Hebrew speech recognition for 12–15-year-olds saying math out loud is a known weak spot and needs an early technical spike.
- **Live voice conversation:** nice-to-have. It complicates the product significantly; the team may push it to the next iteration.
- **Interactive artifacts:** the agent picks from a library of pre-built templates for common cases and fills them with the problem at hand. The final design is the team's call. Suggested starting set:
  - Function grapher (linear functions, slope, intersections)
  - Geometry construction (angles, triangles, angle bisectors)
  - Step-by-step equation balancer
  - Number line (negative numbers, inequalities)
  - Quick quiz (multiple choice and short answer)

## Pedagogy and adaptivity

Teaching is dynamic: the tutor starts Socratic and escalates support based on how the student is doing. This is the behavior the agent should adopt by default.

**Escalation ladder**

1. **Socratic questioning:** guiding questions; the tutor does not give the answer.
2. **Guided walkthrough:** when frustration is detected, the tutor walks through the solution one small nudge and question at a time.
3. **Reinforcement:** a follow-up question applying the same principle at an easier level, to confirm it stuck.
4. **Full worked solution:** only as a last resort.

**Adapting to the student.** The teaching strategy adapts to the student's perceived state, stated preferences and past feedback. It also adapts to the student's level and track (הקבצה); this is required.

**Cold start.** The MVP adapts to the individual student. The demo uses synthetic student personas. Learning from the general user pool and from similar-student cohorts is designed in now but switched on later, once real anonymized data exists.

**Detecting frustration.** Reading emotion from typed text alone is unreliable. The MVP should rely on simple behavioral signals: repeated wrong answers, long pauses, and short or negative replies.

## Curriculum grounding

Content follows the Ministry of Education's official [grades 7–9 math curriculum](https://meyda.education.gov.il/files/Curriculum/math_7_9.pdf) (תוכנית הלימודים במתמטיקה לכיתות ז-ט).

- **Structure:** three domains, Numbers and Operations, Algebra and Geometry, at about 150 class hours per year ([source](https://www.trump.org.il/wp-content/uploads/2024/11/Middle-School-Mathematics-Curriculum-Theory-and-Practice_Niza-Sion.pdf)).
- **Spiral progression:** topics come back across grades 7–9 ([source](https://timssandpirls.bc.edu/timss2015/encyclopedia/countries/israel/)). This suits a skill-map model that tracks mastery per skill, not per chapter.
- **Yearly updates:** the Ministry publishes yearly emphasis and pacing documents, such as the [grade 7 document](https://meyda.education.gov.il/files/Pop/0files/matmatika/Chativat-Beynayim/tashpaz/prisaAmat_7.pdf). The curriculum should be versioned data the agents read, not hardcoded into prompts.
- **Terminology:** Hebrew math terms (משוואה, שיפוע, חוצה זווית) must match the textbooks exactly. A curated glossary should be a QA asset.

## Teacher view

The MVP includes a simple teacher view of student sessions. It is the main thing that will persuade the demo audience.

- Session summary: topics covered and how the student did
- Misconceptions the tutor detected
- The teaching path the tutor chose, and where it escalated on the ladder

Full educator tools for writing specifications and generating content come later.

## Privacy and data

No personal information about minors is kept in persistent memory. Users are aged 12–15.

- Sessions are short-lived. Anything retained is fully anonymized and aggregated.
- Anonymized signals are the data source for the future cohort and general-pool adaptivity layer.
- Voice audio is processed for transcription only and not stored.
- The demo runs on synthetic personas, so no real student data is needed.
- Compliance with Israeli privacy law for minors must be checked before any public release.

## Risks, assumptions and open items

**Risks**

- Rendering mixed Hebrew and math text (right-to-left around left-to-right) in chat and in artifacts
- Hebrew speech recognition accuracy for young speakers saying math out loud
- Unreliable frustration detection, which could escalate support too early or too late
- Hebrew terminology drifting from the textbooks
- Keeping up with yearly curriculum updates

**Assumptions**

- Voice audio is not stored, in line with the no-persistent-data rule for minors.
- Synthetic personas cover enough grades, tracks and misconception types for a convincing demo.
- The demo runs on teachers' laptops or a projected screen.

**Nice-to-haves**

- Live voice conversation
- Mobile web, if it comes almost for free

**Open items for the team**

- [ ] Final design of the artifact template library
- [ ] Technical spike on Hebrew speech recognition for math
- [ ] Choose the MVP frustration signals and the ladder's escalation thresholds
- [ ] Define the skill map and how the curriculum is stored as versioned data
- [ ] Define what the demo has to show for the teaching staff to call it a success
- [ ] Decide whether live voice stays in the MVP
