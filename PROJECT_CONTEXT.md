# ShasthyaDrishti — Project Context for GPT and Report Writing

Use this file as the short project brief when asking GPT to help with reports, presentations, or documentation. For exact implementation details, consult the linked source files in this project.

## Project summary

ShasthyaDrishti is a local academic prototype for early screening research on diabetes and hypertension. It has a React/Vite frontend and a FastAPI backend. Predictions use four saved machine-learning model packages. The project is for research and demonstration only: it is not a diagnostic tool, a treatment recommendation system, or a validated predictor of future disease.

## Current local run

- Frontend: `http://127.0.0.1:5173/`
- Backend API: `http://127.0.0.1:8000/`
- Health check: `http://127.0.0.1:8000/api/health`
- Current launch check: frontend returned HTTP 200; API health returned `status: ok` and reported 4 loaded models.
- These are localhost addresses. They are available on the computer running the app and are not public internet links.

## Main user-facing features

- Guest quick screening and account-protected detailed screening.
- Account registration, login, logout, profile update/deletion, and screening history.
- Consent is required before a screening. Detailed screening also requires confirmation of the research glucose scale.
- Research pages expose model information, historical/nested metrics, fairness summaries, and global feature-importance information.
- The dashboard and navigation support English and Bangla.
- The UI can produce printable reports.

## Models and evaluation

There are four model packages: diabetic quick, diabetic detailed, hypertensive quick, and hypertensive detailed. Their exact thresholds, historical metrics, nested-validation metrics, source phases, and model hashes are in `backend/reports/model_registry.json`; the underlying artifacts are in `backend/models/`.

| Model | Historical ROC-AUC | Nested-validation ROC-AUC (mean ± SD) |
|---|---:|---:|
| Diabetes, quick | 0.694 | 0.716 ± 0.039 |
| Diabetes, detailed | 0.849 | 0.858 ± 0.016 |
| Hypertension, quick | 0.787 | 0.756 ± 0.014 |
| Hypertension, detailed | 0.856 | 0.848 ± 0.009 |

These are internal research results. The README and notebook state that the historical test set is not an independent external evaluation; do not describe these figures as clinical validation or evidence of diagnostic accuracy. For reports, state which metric and evaluation split is being discussed, and cite the registry or research CSVs.

## Data and safety boundaries

- The project is intended for synthetic/research data only.
- Detailed glucose values use a synthetic dataset scale because the units have not been verified.
- The backend stores screening result flags/history with consent, not raw measurement history.
- Vitals are intentionally left blank in the dashboard because raw measurements are not stored.
- Do not claim the system diagnoses disease, predicts future onset, recommends treatment, or has been externally validated.

## Useful project files

- `README.md` — setup, features, and project limitations.
- `frontend/src/Portal.jsx` — main application screens and user flows.
- `frontend/src/main.jsx` and `frontend/src/index.css` — frontend entry point and styles.
- `backend/app.py` — API endpoints, accounts, consent checks, and saved history.
- `backend/predict.py` — model loading and prediction logic.
- `backend/reports/model_registry.json` — model versions, thresholds, hashes, and evaluation metrics.
- `backend/reports/verified_metrics.csv` and `backend/research/` — research and evaluation outputs.
- `notebooks/ShasthyaDrishti_Beginner_Colab.ipynb` — beginner-oriented model exploration/training notebook.

## Build and run

From the project root, start the backend in one terminal:

```powershell
cd backend
uvicorn app:app --host 127.0.0.1 --port 8000
```

Start the frontend in another terminal:

```powershell
cd frontend
npm install
npm run dev -- --host 127.0.0.1
```

The frontend proxies `/api` requests to the backend. For a containerised deployment, run `docker compose up -d --build` from the project root (see `README.md`). Any public deployment still needs HTTPS, a security review and independent model validation.

## Report-writing guidance

Keep the distinction clear between the application features, the saved model experiments, and validated clinical evidence. When summarizing results, include the model name, quick/detailed mode, metric, and whether the value is historical or nested validation. Mention the research-only scope and the unverified glucose units where relevant.
