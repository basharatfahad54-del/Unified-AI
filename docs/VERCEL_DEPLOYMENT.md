# Vercel deployment

Two Vercel projects are used: one for the FastAPI backend and one for the Vite frontend.

## 1. Backend project

In Vercel → the backend project → **Settings**:

- **Root Directory:** `backend`
- **Framework Preset:** FastAPI (`backend/vercel.json` also pins this)
- **Build Command / Install Command:** leave the framework defaults
- **Python version:** 3.12 (`backend/.python-version`)

`backend/api/index.py` re-exports `app.main:app`, and `backend/main.py` also exports it, so
Vercel's FastAPI entrypoint detection can load the API either way. `backend/vercel.json`
allows up to 60 seconds for report generation and document extraction.

### Environment variables

Add these under **Environment Variables** (Production and Preview):

| Variable | Value |
| --- | --- |
| `CORS_ORIGINS` | `https://frontend-1tyd.vercel.app,http://localhost:5173,http://127.0.0.1:5173` |
| `CORS_ALLOW_ORIGIN_REGEX` | `https://.*\.vercel\.app` |
| `HISTORY_DB_PATH` | leave unset to use writable `/tmp` on Vercel |

Optional, only if those features are needed:

| Variable | Purpose |
| --- | --- |
| `LLM_API_KEY` | enables LLM and hybrid LLM rewriting |
| `LLM_BASE_URL` | OpenAI-compatible base URL; defaults to `https://api.openai.com/v1` |
| `LLM_MODEL` | model name; defaults to `gpt-4o-mini` |
| `LOCAL_MODEL_NAME` | enables local-model mode when optional ML packages are installed |

Do not add API keys to the repository. Local-model packages remain optional in
`backend/requirements.txt` and are imported lazily by `app/services/model_manager.py`.

### Upload size

Vercel Functions accept request bodies up to 4.5 MB by default. The app itself accepts
documents up to 15 MB locally. To accept larger uploads on Vercel, enable Fluid compute
(already set in `backend/vercel.json`), set function memory to **Performance (4 GB)**
in the dashboard, add `VERCEL_SUPPORT_LARGE_REQUEST_BODY=1`, and redeploy. This option
requires a Pro/Enterprise team.

### Deployment Protection

The current backend URL returns `302` to `vercel.com/sso-api` before reaching FastAPI.
This is Vercel Authentication, not an app error. For a public API:

**Settings → Deployment Protection → Vercel Authentication → Disabled → Save**

Then redeploy and verify:

```bash
curl -i https://backend-fahad-ca9f.vercel.app/health
curl -i https://backend-fahad-ca9f.vercel.app/docs
```

`GET /health` must return JSON with `"status":"ok"`.

## 2. Frontend project

In Vercel → the frontend project → **Settings**:

- **Root Directory:** `frontend`
- **Framework Preset:** Vite
- **Build Command:** `npm run build`
- **Output Directory:** `dist`

Add this environment variable for **Production**, **Preview**, and **Build**:

```text
VITE_API_BASE_URL=https://backend-fahad-ca9f.vercel.app
```

Do not append `/api`. Backend routes are mounted at the root (`/v1/...`, `/health`).
A committed `frontend/.env.production` provides the same default, but a Vercel
Environment Variable is authoritative and Vite embeds it at build time. Redeploy the
frontend after changing it.

`frontend/vercel.json` adds the SPA rewrite so direct navigation to
`https://frontend-1tyd.vercel.app/humanizer` serves `index.html`.

## 3. Verify end-to-end

```bash
curl -i https://backend-fahad-ca9f.vercel.app/health
curl -i https://backend-fahad-ca9f.vercel.app/openapi.json
curl -i https://frontend-1tyd.vercel.app/humanizer
```

In the deployed Settings page, the API base URL should show the backend URL and the
health pill should say `Unified AI Humanizer v1.0.0 (ok)`.

## History persistence note

Vercel's source filesystem is read-only, so history uses
`/tmp/unified-ai-humanizer/history.db` when `VERCEL` is set. That file is writable but
ephemeral: data can disappear when a function instance is recycled. For durable history,
connect a managed database (Vercel Postgres/KV or another hosted database) later. All
other features are stateless and are not affected.
