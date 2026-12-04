# Developer turn: QuickQuiz frontend wiring

- Fixed D-S10-10 (422 handler returns only loc and type) and flipped the older D-S1-05 test.
- Mounted QuickQuiz in TutorChat from the artifact SSE part, with artifact_failed text fallback, answerArtifact and getTeacherRows in api.ts, locking after first verdict.
- Added a minimal teacher panel (TeacherArtifactRows) driven by teacher_rows; 6 new unverified strings.
- Fixed ui_strings_check.py for human-verified aiDisclosure keys.
- make check exit 0 (backend 282, frontend 441, QA 297). Spec gap: no teacher view existed in the frontend; architecture mentions a non-existent /teacher-view endpoint.
