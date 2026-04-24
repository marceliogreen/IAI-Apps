# Adversial Agentic Wireless Exploration Demo Guide

This folder contains the fastest way to run the project for quick demos and smoke testing.

For the full web experience with automated checks, use the user-facing launcher from repo root:

```bash
./user_demo.sh up --open
```

## Best options for a quick check

### 1. Offline Python demo

This is the safest option for a quick local run because it does not depend on the full web stack.

```bash
demo/setup_demo_env.sh
demo/run_demo_fast.sh
```

Use `demo/run_demo.sh` for the full CLI demo, or `demo/run_streamlit.sh` for the Streamlit version.

### 2. Full app stack

From the repository root:

```bash
./user_demo.sh up --open
```

Then open:

- Frontend: `http://localhost:5173`
- API: `http://localhost:8000`

## What the project demonstrates

Adversial Agentic Wireless Exploration treats antenna placement as a minimax optimization problem:

1. A defender chooses an antenna placement.
2. An adversary searches for the worst environmental perturbation.
3. The simulator scores the placement under that attack.
4. The optimizer updates toward a more robust placement.

The goal is not just strong average coverage, but coverage that remains stable under worst-case conditions.

## Repo notes

- The React app lives in `web/`.
- The FastAPI backend lives in `api/`.
- The lightweight local demo is `demo.py`.
- The Streamlit interface is `demo_streamlit.py`.
- Cached demo artifacts are included so the presentation path stays reliable.

## Manual run commands

### Backend

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r api/requirements.txt
./run_api.sh
```

### Frontend

```bash
cd web
npm install
npm run dev
```

## Sanity checks

The project was cleaned up so these common checks are easy to run:

```bash
cd web
npm run lint
npm run build
```
