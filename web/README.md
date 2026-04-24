# Adversial Agentic Wireless Exploration Web App

This is the React + TypeScript frontend for Adversial Agentic Wireless Exploration.

## Local development

```bash
npm install
npm run dev
```

The Vite dev server runs on `http://localhost:5173` by default.

## Expected backend

The frontend expects the FastAPI backend from `../api` to be running on `http://localhost:8000` unless a different API base URL is configured through Vite environment variables.

From the repository root:

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r api/requirements.txt
./run_api.sh
```

## Validation

```bash
npm run lint
npm run build
```

## Main views

- `/` for the landing page
- `/tour` for the guided walkthrough
- `/free-play` for manual experimentation
