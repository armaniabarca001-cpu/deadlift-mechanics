# Deadlift Mechanics

Upload a short deadlift clip and get back a skeleton-overlay video plus a
Claude-generated form review.

MVP scope: stateless (no accounts, no database), clips capped at 20s / 50MB,
single Railway service.

## Local development

Backend (from `backend/`):

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export ANTHROPIC_API_KEY=sk-ant-...
uvicorn app.main:app --reload --port 8000
```

Frontend (from `frontend/`), in a separate terminal:

```sh
npm install
npm run dev
```

The Vite dev server proxies `/api` to `http://localhost:8000`, so open the
Vite URL (usually `http://localhost:5173`) and use the app from there.

You'll also need `ffmpeg` installed locally (`brew install ffmpeg` on macOS)
for the video re-encode step.

## Docker (production shape)

```sh
docker build -t deadlift-mechanics .
docker run -p 8000:8000 -e ANTHROPIC_API_KEY=sk-ant-... deadlift-mechanics
```

Then open `http://localhost:8000` - this single container serves both the
API and the built frontend.

## Deploying

Push to `main`; Railway builds from the `Dockerfile`. Set `ANTHROPIC_API_KEY`
in the Railway service's Variables tab before the first real request (video
processing works without it, but the Claude analysis call will fail).
