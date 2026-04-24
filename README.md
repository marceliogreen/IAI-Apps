# Adversarial Agentic Wireless Exploration

Adversarial Agentic Wireless Exploration is an interactive project on robust wireless antenna placement under worst-case interference and environmental stress.

It is designed to work in two settings:

- **Classroom mode**: a clean, reliable path for demos and instruction.
- **Public mode**: a polished interactive app suitable for technical showcases.

<img width="2352" height="1532" alt="image" src="https://github.com/user-attachments/assets/2d050864-8de7-4dcf-8468-157ad1517074" />

## Why This Is Interesting

This project frames deployment as a minimax game:

1. A defender proposes an antenna placement.
2. An adversarial agent searches for harmful perturbations.
3. The system evaluates placement quality under stress.
4. The optimizer moves toward placements that remain reliable.

The focus is resilience, not just average-case performance.

## Quick Start (Recommended)

Run the full app with checks and optional browser open:

```bash
./user_demo.sh up --open
```

Common commands:

```bash
./user_demo.sh up --open
./user_demo.sh restart --open
./user_demo.sh test
./user_demo.sh logs
./user_demo.sh down
```

After startup:

- Frontend: `http://127.0.0.1:5173`
- Backend API: `http://127.0.0.1:8000`
- API docs: `http://127.0.0.1:8000/docs`

## Fast Offline Demo (No Docker)

For quick local exploration:

```bash
demo/setup_demo_env.sh
demo/run_demo_fast.sh
```

Other demo paths:

- `demo/run_demo.sh`: full CLI demo
- `demo/run_streamlit.sh`: Streamlit interface

## Manual Development Setup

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

## Project Layout

- `web/`: React frontend (tour + free-play mode)
- `api/`: FastAPI backend (evaluate, optimize, attack search)
- `demo.py` and `demo/`: lightweight demo workflows
- `demo_streamlit.py`: Streamlit demo path
- `studio/`: Streamlit-based experimentation studio

## Validation

```bash
cd web
npm run lint
npm run build
```

See `demo/README.md` for demo-specific details.
