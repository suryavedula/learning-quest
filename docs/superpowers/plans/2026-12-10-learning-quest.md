# Learning Quest Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A private, hosted, gamified web app that turns Surya's course subscriptions into a daily 3-hour morning plan (Learn, Move, Build, Interview, Explain) with an OpenAI-powered coach.

**Architecture:** One FastAPI service that serves a JSON API and the built React app as static files, in one Docker container. Mission picking, XP, streaks and spaced recall are deterministic Python (unit-tested). The OpenAI model is used only for language work (why-lines, rating explanations, recall questions, weekly review, video outlines), behind one adapter so it can be faked in tests and swapped later.

**Tech Stack:** Python 3.12, FastAPI, SQLModel (SQLite locally, Postgres when hosted via `DATABASE_URL`), pydantic-settings, `openai` Python SDK, pytest, httpx. Frontend: React 18 + Vite + TypeScript, Vitest + Testing Library. Docker.

**Spec:** Learning Quest: design — https://claude.ai/artifact/EFr7f1uJsZSGMSRHRKRvVR

## Global Constraints

- Single user. Every `/api/*` route except `/api/login` and `/api/health` requires a session; a missing or bad session returns 401.
- No secrets in the repo: `OPENAI_API_KEY`, `OPENAI_MODEL`, `APP_PASSWORD_HASH`, `SESSION_SECRET`, `DATABASE_URL` come from environment only. `OPENAI_MODEL` has no default; check the current OpenAI model list at build time.
- Timezone `Europe/Zurich` for all "today" and streak logic.
- Schedule (weekdays): Learn 06:30–07:30, Move 07:30–08:00, Build 08:15–09:15, Interview 09:30–10:15, Explain 10:15–10:30. Afternoon bonus 14:00–15:30.
- XP: mission 50; explanation 25; explanation rated clear +25; full day (3 missions + Move) +50; Move 30; Friday video 50; weekly agency answer 25; course/module finished 200.
- Levels every 1,000 XP: Learner, Practitioner, Builder, Engineer, Interview-ready (cap at last name).
- Streak: a weekday counts when Move is done AND at least one mission is done. Weekends never break it. One freeze per ISO week auto-covers one missed weekday.
- Weekly quest: 12 of 15 missions in an ISO week → +150 XP once.
- Afternoon block unlocks after 10 full days total; locks again in any ISO week that ends with fewer than 3 full days, until the next week with ≥3.
- Active recall intervals: 1, 3, 7, 21 days. Miss → back to 1 day. Clear → next interval.
- Mission picking: eligible verdicts are `focus`, `sprint`, `dip`; never `park`, `cancel`, `archive`. Score = `value / effort_minutes`; ties broken by earliest `expires_on` (None last). Friday's Interview block is replaced by a `video` mission.
- Coach never performs actions on external sites. Logging a mission must be one request.
- UI copy: never guilt; a missed day shows "Fresh start today", nothing else.

## Review Focus

1. Day boundaries near midnight Zurich time and DST changes: "today" must use Zurich local date, not UTC. → test in Task 5.
2. OpenAI down, slow or returning malformed JSON: the app must still show missions and log completions; coach text falls back to a fixed sentence. → test in Task 6.
3. Logging the same mission twice (double tap, phone + laptop): XP must not double. → test in Task 4.
4. No eligible course for a block (all parked): show a "free choice" mission instead of crashing. → test in Task 3.
5. Weekend visits: Today shows a rest-day card, streak untouched. → test in Task 4.

---

### Task 1: Backend skeleton, config, models, seed data

**Files:**
- Create: `backend/app/main.py`, `backend/app/config.py`, `backend/app/db.py`, `backend/app/models.py`, `backend/app/seed.py`, `backend/pyproject.toml`
- Test: `backend/tests/test_seed.py`, `backend/tests/conftest.py`

**Interfaces:**
- Produces:
  - `Settings` (pydantic-settings) fields: `openai_api_key: str|None`, `openai_model: str|None`, `app_password_hash: str`, `session_secret: str`, `database_url: str = "sqlite:///./quest.db"`, `tz: str = "Europe/Zurich"`.
  - `get_session()` FastAPI dependency yielding a SQLModel `Session`.
  - Models: `Course(id, name, platform, url, access: Literal["lifetime","yearly","time_limited","unknown"], expires_on: date|None, price: str|None, verdict: Literal["focus","sprint","dip","park","cancel","archive"], blocks: list[str] (JSON; subset of "learn","build","interview"), skills: list[str] (JSON), value: int 1-5, effort_minutes: int, progress_pct: int 0-100, next_lesson: str|None, notes: str|None)`
  - `Mission(id, day: date, block: Literal["learn","build","interview","video","afternoon"], course_id: int|None, title: str, why: str, status: Literal["planned","done","skipped"], explanation: str|None, rating: Literal["clear","fuzzy"]|None)`, unique on `(day, block)`.
  - `DayLog(day: date PK, move_done: bool, agency_answer: str|None)`
  - `XpEvent(id, day: date, kind: str, amount: int, ref: str)` unique on `(kind, ref)`.
  - `RecallItem(id, mission_id, concept: str, due_on: date, interval_idx: int 0-3)`
  - `seed(session)` idempotent: inserts the 14 courses from `course-inventory` with verdicts: focus = HelloInterview, Maven Beyond Evals, IIT KGP, Mu; sprint = Practical DevSecOps; dip = InterviewReady, Maven Problem-First, ByteByteGo, KodeKloud, Orai; park = AIEngg; cancel = Escbash, BuilderPro; archive = CTO Academy. KodeKloud `expires_on=2027-05-31`, `price="INR 9,999/yr"`. Manifold AI Learning as `park` with notes "details unknown".
  - `GET /api/health` → `{"ok": true}`.

- [ ] **Step 1: Write failing tests** `test_seed_inserts_15_courses_once` (run `seed` twice, count == 15), `test_kodekloud_expiry` (expires_on == date(2027,5,31)), `test_health_ok`.
- [ ] **Step 2: Run** `cd backend && pytest -q` → FAIL (modules missing).
- [ ] **Step 3: Implement** the files above; `conftest.py` provides an in-memory SQLite engine and a `client` fixture with auth overridden.
- [ ] **Step 4: Run** `pytest -q` → PASS.
- [ ] **Step 5: Commit** `feat(backend): skeleton, models, seed`.

### Task 2: Single-user login

**Files:**
- Create: `backend/app/auth.py`, `backend/scripts/hash_password.py`
- Test: `backend/tests/test_auth.py`

**Interfaces:**
- Produces: `POST /api/login {password}` → sets signed `lq_session` cookie (HttpOnly, Secure when not localhost, SameSite=Lax, 30 days); `POST /api/logout`; dependency `require_user()` raising 401. Password checked with `bcrypt` against `app_password_hash`. Login rate limit: 5 failures per 15 minutes → 429.

- [ ] **Step 1: Tests** `test_login_wrong_password_401`, `test_login_ok_sets_cookie`, `test_protected_route_401_without_cookie`, `test_sixth_failed_login_429`.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement** with `itsdangerous.TimestampSigner`.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat(backend): single-user login`.

### Task 3: Mission picker

**Files:**
- Create: `backend/app/picker.py`
- Test: `backend/tests/test_picker.py`

**Interfaces:**
- Produces: `pick_block(courses: list[Course], block: str, today: date) -> Course | None` and `plan_day(courses, today: date) -> dict[str, Course | None]` with keys `learn`, `build`, `interview` (Friday: `video` instead of `interview`, course = the focus course with the most recent clear explanation, may be None).

- [ ] **Step 1: Tests**
  - `test_excludes_park_cancel_archive`
  - `test_highest_value_per_minute_wins` (course A value 5, effort 50 → 0.10; course B value 4, effort 25 → 0.16; assert B is picked)
  - `test_tie_broken_by_earliest_expiry` (equal score; expires 2027-01-10 beats 2027-05-31 beats None)
  - `test_only_courses_listing_block` (course with blocks ["learn"] never picked for build)
  - `test_friday_has_video_not_interview` (date 2026-12-11)
  - `test_no_eligible_returns_none` (Review Focus 4)
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement**; pure functions, no DB.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat: deterministic mission picker`.

### Task 4: Game engine and Today/log API

**Files:**
- Create: `backend/app/game.py`, `backend/app/routes_today.py`
- Test: `backend/tests/test_game.py`, `backend/tests/test_today_api.py`

**Interfaces:**
- Consumes: `plan_day` (Task 3), models (Task 1).
- Produces:
  - `award(session, day, kind, amount, ref) -> bool` (False if `(kind, ref)` exists).
  - `total_xp(session) -> int`, `level(xp: int) -> tuple[str, int, int]` (name, xp into level, 1000).
  - `streak(session, today: date) -> int`, `full_days(session) -> int`, `afternoon_unlocked(session, today) -> bool`, `week_progress(session, today) -> tuple[int, int]` (done, 15).
  - `GET /api/today` → `{date, is_weekend, schedule:[{block,start,end,mission|null}], move_done, streak, xp, level, week:{done,target}, afternoon_unlocked, alerts:[str]}`; creates planned missions for today if absent. Alerts include any course with `expires_on` within 60 days and the DevSecOps "lab window unknown" note while its notes contain "window unknown".
  - `POST /api/missions/{id}/complete {explanation?: str}` → marks done, awards mission (+explanation), full-day and weekly-quest bonuses when reached; returns updated `/api/today` payload.
  - `POST /api/missions/{id}/skip`, `POST /api/move/complete`, `POST /api/agency {answer}`.

- [ ] **Step 1: Tests**
  - `test_streak_requires_move_and_one_mission`
  - `test_weekend_does_not_break_streak` (Fri done, Mon done → 2)
  - `test_freeze_covers_one_missed_weekday_per_week`
  - `test_full_day_bonus_once`
  - `test_weekly_quest_at_12_of_15_once`
  - `test_afternoon_unlocks_after_10_full_days_and_relocks`
  - `test_level_names_and_cap` (0 → Learner, 4,500 → Interview-ready, 9,000 → Interview-ready)
  - `test_double_complete_no_double_xp` (Review Focus 3)
  - `test_weekend_today_is_rest_day` (Review Focus 5)
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat: XP, streaks, today API`.

### Task 5: Zurich time helper

**Files:**
- Create: `backend/app/clock.py`
- Test: `backend/tests/test_clock.py`

**Interfaces:**
- Produces: `today_local(now_utc: datetime | None = None) -> date` using `zoneinfo.ZoneInfo(settings.tz)`. All routes call this, never `date.today()`.

- [ ] **Step 1: Tests** `test_2330_utc_is_next_day_in_zurich_winter` (2026-12-10T23:30Z → 2026-12-11), `test_dst_switch` (2027-03-28T00:30Z → 2027-03-28).
- [ ] **Step 2–4: Run fail, implement, run pass.**
- [ ] **Step 5: Commit** `feat: Zurich-local day`.

### Task 6: OpenAI coach adapter

**Files:**
- Create: `backend/app/coach/llm.py`, `backend/app/coach/prompts.py`, `backend/app/coach/service.py`
- Test: `backend/tests/test_coach.py`

**Interfaces:**
- Produces:
  - `class LLM(Protocol): def json(self, system: str, user: str, schema: dict) -> dict`
  - `OpenAILLM(LLM)` using the Responses API with structured output (JSON schema), timeout 20 s, 1 retry. `FakeLLM(responses: list[dict])` for tests.
  - `why_line(llm, course, block) -> str` (≤ 20 words)
  - `rate_explanation(llm, concept, explanation) -> {"rating": "clear"|"fuzzy", "follow_up": str|None}`
  - `smaller_mission(llm, mission, minutes: int) -> str`
  - Every function catches errors/invalid JSON and returns a fallback: why = "Picked for the most value per minute toward your target role."; rating = `{"rating": None, "follow_up": None}` (no bonus XP); smaller = "Do the first 10 minutes of this lesson."
- Wire: Task 4's complete endpoint calls `rate_explanation` when an explanation is given and awards +25 when clear; `GET /api/today` fills `why` via `why_line` once per mission (stored).

- [ ] **Step 1: Tests** `test_rate_clear_awards_bonus` (FakeLLM), `test_invalid_json_falls_back`, `test_timeout_falls_back_and_mission_still_logs` (Review Focus 2), `test_why_line_cached_once`.
- [ ] **Step 2–4.**
- [ ] **Step 5: Commit** `feat: OpenAI coach behind adapter`.

### Task 7: Active recall and Friday video

**Files:**
- Create: `backend/app/recall.py`, `backend/app/routes_recall.py`
- Test: `backend/tests/test_recall.py`

**Interfaces:**
- Produces:
  - On mission complete with explanation: create `RecallItem(concept=mission.title, due_on=day+1, interval_idx=0)`.
  - `due_items(session, today) -> list[RecallItem]` (max 5, oldest due first).
  - `GET /api/recall` → `[{id, question}]`; question from `llm` (`recall_question(llm, concept, explanation)`; fallback "Explain {concept} from memory in 3 sentences.").
  - `POST /api/recall/{id} {answer}` → `rate_explanation`; clear → `interval_idx+1`, `due_on = today + [1,3,7,21][idx]`; fuzzy/None → idx 0, due tomorrow. Past idx 3 and clear → item retired.
  - Video mission: `video_outline(llm, concept, journal) -> {"outline": [str], "followups": [str]}` (3–5 outline points, 2–3 follow-ups). Mission statuses for video add sub-steps stored in `explanation` JSON: `{"scripted":bool,"recorded":bool,"published":bool}`; XP 50 on `recorded`.

- [ ] **Step 1: Tests** `test_intervals_1_3_7_21`, `test_miss_resets_to_1_day`, `test_max_5_due`, `test_video_xp_on_recorded_once`.
- [ ] **Step 2–4.**
- [ ] **Step 5: Commit** `feat: spaced recall and video missions`.

### Task 8: Courses, skills, journal, weekly review APIs

**Files:**
- Create: `backend/app/routes_courses.py`, `backend/app/review.py`
- Test: `backend/tests/test_courses_api.py`

**Interfaces:**
- Produces: `GET /api/courses`, `PATCH /api/courses/{id}` (progress_pct 0–100 validated, verdict, expires_on, next_lesson, notes); `GET /api/skills` → `[{skill, done, target}]` for skills `ml_system_design, evals, model_internals, ai_security, mlops, communication`, `done` = done missions tagged with that skill, target 40 each; `GET /api/journal?q=` → done missions with explanations, newest first, substring search; `GET /api/review/weekly` → `{summary, renewals:[{course, expires_on, suggestion}]}` via LLM with fallback listing counts only.

- [ ] **Step 1: Tests** `test_patch_progress_bounds_422`, `test_skills_counts`, `test_journal_search`, `test_review_fallback_without_llm`.
- [ ] **Step 2–4.**
- [ ] **Step 5: Commit** `feat: courses, skills, journal, review APIs`.

### Task 9: Frontend Today screen

**Files:**
- Create: `frontend/` (Vite React TS), `frontend/src/api.ts`, `frontend/src/pages/Today.tsx`, `frontend/src/pages/Login.tsx`, `frontend/src/components/MissionCard.tsx`, `frontend/src/components/RecallQuiz.tsx`
- Test: `frontend/src/pages/Today.test.tsx`

**Interfaces:**
- Consumes: Task 4, 6, 7 endpoints.
- Produces: mobile-first Today screen matching the spec sketch: header (level, XP, streak, week x/15), recall quiz first when items are due, schedule list with Open link, Complete (with 3-field explanation: What is it / Why does it matter / Where would I use it at work), Skip, "Smaller version", Move button, alerts. Weekend → rest-day card. Missed yesterday → "Fresh start today".

- [ ] **Step 1: Tests** `renders five blocks on a weekday`, `shows rest day on weekend`, `complete posts explanation and updates XP`, `recall quiz shown before schedule when items due`.
- [ ] **Step 2–4:** `npm test` fail → implement → pass.
- [ ] **Step 5: Commit** `feat(frontend): today screen`.

### Task 10: Frontend Map, Skills, Journal

**Files:**
- Create: `frontend/src/pages/Map.tsx`, `Skills.tsx`, `Journal.tsx`, `frontend/src/components/Nav.tsx`
- Test: `frontend/src/pages/Map.test.tsx`

**Interfaces:**
- Produces: Map groups course cards by verdict (Focus, Sprint later, Dip in, Park, Cancel at renewal, Archive) with access badge, renewal countdown in days, progress bar and inline edit; Skills bars; Journal searchable list.

- [ ] **Step 1: Tests** `groups by verdict in fixed order`, `shows days until renewal`, `edit progress patches course`.
- [ ] **Step 2–4.**
- [ ] **Step 5: Commit** `feat(frontend): map, skills, journal`.

### Task 11: Coach evals

**Files:**
- Create: `evals/rate_explanation.jsonl` (20 cases: 10 clear, 10 fuzzy, written from evals/RAG/fraud/KYC topics), `evals/run_evals.py`
- Test: run script

**Interfaces:**
- Produces: `python evals/run_evals.py --model $OPENAI_MODEL` prints accuracy and writes `evals/results/<date>.json`. Target ≥ 85% agreement; below that, adjust `prompts.py`.

- [ ] **Step 1:** Write cases. **Step 2:** Run against the real model. **Step 3:** Record result in README. **Step 4: Commit** `feat: coach evals`.

### Task 12: Container and deploy

**Files:**
- Create: `Dockerfile` (multi-stage: build frontend, then Python image serving `frontend/dist` via `StaticFiles` at `/`), `README.md` (setup, env vars, hash_password usage), `.env.example` (names only)
- Test: `docker build` + container smoke test

**Interfaces:**
- Produces: image listening on `$PORT` (default 8000). Host: chosen with Surya before this task (recommendation: Fly.io with a 1 GB volume for SQLite, or Render with managed Postgres). Secrets set in the host's dashboard by Surya.

- [ ] **Step 1:** `docker build -t learning-quest .` → succeeds.
- [ ] **Step 2:** `docker run -e ... -p 8000:8000` then `curl localhost:8000/api/health` → `{"ok":true}`.
- [ ] **Step 3:** Deploy; open the URL on phone; log in; complete a test mission.
- [ ] **Step 4: Commit** `chore: docker and deploy docs`.

### Outside the code (after deploy)

- Google Calendar: create recurring weekday events Learn 06:30, Move 07:30, Build 08:15, Interview 09:30, Explain 10:15 (Europe/Zurich), after Surya confirms.
- Morning message: a weekday 06:15 scheduled check-in in this project that posts today's missions (reads `/api/today` with a read-only token added in a follow-up if needed).
- Progress reader (desktop browser) is v2, not in this plan.
