# Learning Quest

A private, gamified learning planner. Every weekday morning it gives you three missions
(Learn, Build, Interview, with a video on Fridays), a mandatory exercise block, a closed-book
recall warm-up, and a coach (OpenAI API) that checks your explanations in your own words.

Design: https://claude.ai/artifact/EFr7f1uJsZSGMSRHRKRvVR · Plan: `docs/superpowers/plans/`

## How it decides
- **Missions** are picked by fixed rules (`backend/app/picker.py`): the course with the most
  value per minute for your target job, ties broken by which subscription expires first.
  Tune a course's `value` (1-5) and `effort_minutes` to change the ranking.
- **XP, streaks, levels, quests** are fixed rules (`backend/app/game.py`). Exercise is mandatory:
  a day only counts for the streak with Move done plus at least one mission.
- **The coach** only does language work (why-lines, rating explanations, recall questions,
  video outlines, weekly review). If OpenAI fails, the app still works with plain fallbacks.

## Run locally
```bash
python -m venv .venv && . .venv/bin/activate && pip install -e "backend[dev]"
python backend/scripts/hash_password.py      # paste output into APP_PASSWORD_HASH
cp .env.example backend/.env                 # fill in the values
cd backend && uvicorn app.main:app --reload  # API on :8000
cd frontend && npm install && npm run dev    # UI on :5173 (proxies /api)
```

## Tests
```bash
cd backend && pytest -q
cd frontend && npm test
```

## Coach evals
20 hand-labelled explanations (10 clear, 10 fuzzy) in `evals/rate_explanation.jsonl`.
```bash
OPENAI_API_KEY=... python evals/run_evals.py --model <model>
```
Target: at least 85% agreement. Results are written to `evals/results/`.

## Deploy (Render free + Neon free Postgres)
Free Render services have no disk, so data lives in a free Neon Postgres database.

1. **Database:** sign up at neon.com, create a project `learning-quest` in Frankfurt,
   and copy its connection string (`postgresql://...sslmode=require`).
2. **App:** on render.com choose **New > Blueprint**, pick this repo. Render reads `render.yaml`.
   Fill in the secrets it asks for:
   - `DATABASE_URL`: the Neon connection string
   - `APP_PASSWORD`: the password you will log in with (or `APP_PASSWORD_HASH` from `scripts/hash_password.py`)
   - `OPENAI_API_KEY`: your OpenAI key
   - `OPENAI_MODEL`: a small model ID from your OpenAI dashboard
   `SESSION_SECRET` is generated for you. Rotating it logs out every device.
3. Open the Render URL, log in, and add it to your phone's home screen.

The free service sleeps after 15 minutes idle, so the first open can take about a minute.

Local Docker run:
```bash
docker build -t learning-quest .
docker run -p 8000:8000 --env-file backend/.env learning-quest
```
Never commit secrets.
