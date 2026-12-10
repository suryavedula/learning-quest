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

## Deploy
One Docker image serves the API and the built web app.
```bash
docker build -t learning-quest .
docker run -p 8000:8000 --env-file backend/.env learning-quest
```
Set `APP_PASSWORD_HASH`, `SESSION_SECRET` (a long random string), `OPENAI_API_KEY`,
`OPENAI_MODEL` and `DATABASE_URL` as secrets on the host. Never commit them.
