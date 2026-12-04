# Pithonix Reel Studio

End-to-end reel creator for uploaded photos and videos. It creates branded title and outro cards, optional narration, vertical reels, thumbnails and downloadable output.

## What works without paid accounts

- Upload images and videos
- Arrange the selected media
- Create a reel in template mode without an AI key
- Generate title cards, outro cards and thumbnails
- Render with FFmpeg
- Use free gTTS with an offline eSpeak NG fallback
- Download the finished MP4

Adding a Gemini API key enables media analysis, AI scripting and AI-generated scenes. ElevenLabs remains optional.

## Repository layout

```text
Reel_creator/
├── Dockerfile            # builds frontend and backend as one Railway service
├── backend/              # FastAPI, FFmpeg pipeline and publishing code
└── frontend/             # React studio interface
```

## Railway deployment

Deploy the repository root. The root Dockerfile builds the React frontend and serves it from the FastAPI service.

Recommended environment variables:

```text
STORAGE_ROOT=/data
GEMINI_MODEL=gemini-2.5-flash
GEMINI_API_KEY=            # optional, enables AI mode
ELEVENLABS_API_KEY=        # optional
```

For persistent uploads and finished reels, attach a Railway volume at `/data`. Without a volume, the working model still runs, but files may be lost after a redeploy.

## Local development

Backend:

```bash
python -m venv .venv
.venv/bin/pip install -r backend/requirements.txt
STORAGE_ROOT=/tmp/reel-studio .venv/bin/uvicorn main:app --app-dir backend --reload
```

Frontend:

```bash
cd frontend
npm install
VITE_BACKEND_URL=http://localhost:8000 npm run dev
```

## Publishing

The application defaults to local-only rendering. Public publishing should remain approval-based. YouTube OAuth can be added inside the app later, or finished videos can be published through the connected social publishing workflow.
