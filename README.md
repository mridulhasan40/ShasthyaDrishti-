# ShasthyaDrishti

Early-screening research prototype for diabetes and hypertension (Bangladesh, DiaBD dataset).
React + Vite frontend, FastAPI backend, four saved scikit-learn ensemble models.

> **Research use only.** Not a medical device. It does not diagnose, rule out, or predict future disease.
> Use synthetic inputs only. Detailed-mode glucose values are on the unverified dataset scale.

## Project layout

```
backend/            FastAPI API (app.py) + model inference (predict.py)
  models/           Four model artifacts (*.joblib) — trusted project files only
  reports/          Model registry (thresholds, hashes, metrics) used by /api/models and /api/research
  research/         Phase 16 research scripts and outputs (fairness, SHAP, nested validation)
  tests/            pytest suite
  verify.py         Reproduce historical metrics: python verify.py path/to/DiaBD.csv
  update_reports.py Regenerate reports/model_registry.json
frontend/           React SPA (src/main.jsx, src/Portal.jsx) served by nginx in production
notebooks/          Training / exploration notebooks
design/             Approved UI reference
```

## Deploy with Docker (recommended)

Requires Docker with Compose v2.

```bash
cp .env.example .env      # adjust APP_PORT / APP_BIND / SD_SECURE_COOKIE
docker compose up -d --build
```

Open http://127.0.0.1:8080. nginx serves the built frontend and proxies `/api/*` to the backend
(same origin, so session cookies work without CORS). The SQLite database lives in the `app-data` volume.

Production checklist:
- Put a TLS-terminating reverse proxy (Caddy, Traefik, a cloud load balancer, …) in front and set `SD_SECURE_COOKIE=1`.
- Keep a single backend worker (login throttling is in memory) or move rate limiting to a shared store.
- Back up the `app-data` volume.
- Before any real-world use: security review, privacy review, and independent clinical validation.

| Variable | Default | Purpose |
|---|---|---|
| `APP_BIND` | `127.0.0.1` | Host interface for the published port (`0.0.0.0` to expose publicly) |
| `APP_PORT` | `8080` | Host port |
| `SD_SECURE_COOKIE` | `0` | `1` marks the session cookie `Secure` (required behind HTTPS) |
| `DATABASE_URL` | empty | Postgres connection string; when empty, SQLite is used |
| `SD_DB` | `/data/app.db` in Docker, `backend/app.db` locally | SQLite path |
| `PORT` | `8000` | Port the backend listens on (set automatically by Render) |

## Free hosting: Vercel + Render + Neon

| Part | Host | Config file |
|---|---|---|
| Frontend | Vercel (Hobby) | `frontend/vercel.json` |
| Backend API | Render (free web service, Docker) | `render.yaml` |
| Database | Neon (free Postgres) | `DATABASE_URL` env var |

Render's free disk is wiped on every restart, so a Postgres database is needed to keep accounts.

1. **Push to GitHub.**
2. **Neon:** create a project at neon.tech and copy the connection string (`postgresql://…?sslmode=require`).
3. **Render:** New + → Blueprint → pick the repo (uses `render.yaml`). When asked, paste the Neon string as `DATABASE_URL`.
   Wait for the deploy, then open `https://<your-service>.onrender.com/api/health`. It should show `"status":"ok"`.
4. **Vercel:** in `frontend/vercel.json`, replace `https://shasthyadrishti-api.onrender.com` with your Render URL and commit.
   Then Add New → Project → import the repo, set **Root Directory = `frontend`**, and deploy.

Vercel forwards `/api/*` to Render, so the browser sees one site: cookies stay first-party and no CORS setup is needed.
Free-tier notes: the Render service sleeps after 15 min without traffic, so the first request after that takes about 30–60 s.

## Local development

Requires Python 3.12 and Node.js 20.19+ (22 recommended).

```bash
# Terminal 1 — backend
cd backend
python -m venv .venv
.venv\Scripts\activate            # macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app:app --reload --port 8000

# Terminal 2 — frontend
cd frontend
npm ci
npm run dev
```

Open http://localhost:5173 (Vite proxies `/api` to port 8000). API docs: http://localhost:8000/api/docs.
VS Code users can use the tasks in `.vscode/tasks.json`.

## Tests

```bash
cd backend && python -m pytest        # API, auth, rate limiting, input validation
cd frontend && npm run build          # production build check
```

CI (`.github/workflows/ci.yml`) runs both and builds the Docker images.

## API

| Method | Path | Notes |
|---|---|---|
| GET | `/api/health` | Models and database check |
| GET | `/api/models` | Registry: thresholds, hashes, historical + nested metrics |
| GET | `/api/research` | Metrics, fairness, global SHAP importance |
| POST | `/api/screen` | `{mode, patient, consent, glucose_confirmed?, save?}`; detailed mode requires sign-in |
| POST | `/api/register`, `/api/login`, `/api/logout` | Cookie session (HttpOnly, SameSite=Strict) |
| GET/PATCH/DELETE | `/api/me` | Profile |
| GET | `/api/history`, DELETE `/api/history/{id}` | Saved screening flags |

Demo input (quick): age 45, Female, height 160 cm, weight 65 kg, family hypertension Yes, others No.
Detailed adds pulse 75, glucose 7 (dataset scale), systolic 130, diastolic 80.

## Limitations

No independent external validation; low precision and subgroup disparities; glucose units and fasting
status unverified. Results show offline global SHAP importance, not personalised explanations.
Only screening flags are stored (with consent); raw measurements are never persisted.
Passwords use salted scrypt; session tokens are stored hashed.
