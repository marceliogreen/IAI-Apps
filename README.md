# Adversial Agentic Wireless Exploration

Adversial Agentic Wireless Exploration is a public project on robust wireless antenna placement under adversarial conditions. The repository includes:

- `web/`: React frontend with guided tour and free-play mode
- `api/`: FastAPI backend for evaluation, attack search, and optimization
- `demo.py` and `demo/`: lightweight local demo path for fast exploration
- `demo_streamlit.py`: Streamlit version of the interactive demo

## Fastest way to run

### Offline demo

```bash
demo/setup_demo_env.sh
demo/run_demo_fast.sh
```

### Full stack

```bash
docker compose up
```

Open `http://localhost:5173` for the frontend and `http://localhost:8000` for the API.

## Manual development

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

## Validation

```bash
cd web
npm run lint
npm run build
```

See [demo/README.md](/Users/marcelinho/IAI%20Apps/demo/README.md) for the quick demo guide.
