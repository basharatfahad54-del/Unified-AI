# Unified AI Humanizer

Full-stack AI writing platform (backend + frontend) with:
- AI text humanization (rule / hybrid / LLM / local-model modes)
- AI-writing pattern detection (heuristic analyzer)
- Document extraction (TXT, MD, DOCX, PDF text extraction)
- AI detection PDF report generation
- Batch processing
- History (SQLite)

## Project Structure

```text
backend/    # FastAPI + processing engine
frontend/   # React + Vite + TypeScript + Tailwind
docs/       # Verification/report docs
```

## Backend Setup

```bash
cd backend
python -m pip install -r requirements.txt   # add requirements-dev.txt for tests
copy .env.example .env   # Windows
python main.py
```

Backend runs at `http://localhost:8000` (docs at `/docs`).

## Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

Frontend runs at `http://localhost:5173`.

The Vite dev server proxies `/api` to `http://localhost:8000` (see `frontend/vite.config.ts`).
You can also set `VITE_API_BASE_URL`.

## Quick Test

```bash
cd backend
python -m pytest -q
```

## Vercel deployment

See [docs/VERCEL_DEPLOYMENT.md](docs/VERCEL_DEPLOYMENT.md) for the backend/frontend
project settings, environment variables, and Deployment Protection steps.

- Frontend: `https://frontend-1tyd.vercel.app/humanizer`
- Backend: `https://backend-fahad-ca9f.vercel.app`
- Backend health: `https://backend-fahad-ca9f.vercel.app/health`

Vite embeds `VITE_API_BASE_URL` at build time. Set it to the backend URL in the frontend
Vercel project and redeploy.

## Notes

- Rule-based humanization and heuristic detection work out of the box.
- LLM mode requires `LLM_API_KEY` in `backend/.env`.
- Local model mode requires `LOCAL_MODEL_NAME` and ML dependencies.
- Fine-tuning pipeline scripts exist, but no model fine-tuning was completed in this workspace.
- AI detection is heuristic/probabilistic and not proof of authorship.
- Scanned/image-only PDFs are not OCR-extracted in this build (clear warning returned).