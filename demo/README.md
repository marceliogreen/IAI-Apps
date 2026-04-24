Create ReadMe: # AdvWireless Studio

> An adversarial minimax framework for wireless antenna placement,
> with an interactive React frontend and FastAPI backend.

**[ Live demo → advwireless.vercel.app ]** *(replace with your URL)*

![demo gif](docs/demo.gif) *(replace with an actual GIF of the tour running)*

---

## What it is

Standard antenna placement tools optimize for **average** signal coverage.
But real networks fail during non-average conditions: interference bursts,
geomagnetic storms, dense urban multipath, UAV relay drift. Average-case
planning systematically misses the tail events that actually cause outages.

AdvWireless Studio reframes placement as an **adversarial minimax problem**
and solves it with two cooperating AI agents. An evolutionary adversary
searches for the worst environmental conditions for any given placement.
A Bayesian optimizer searches for the placement that holds up best against
the adversary's best attack. The result: antenna placements that are
**robust by construction**, not by accident.

Built as the term project for **CPSC 7760 — Industrial AI Applications**
at Yale. The adversary agent reduces outage rates by roughly half compared
to standard planning tools under equivalent compute budget.

---

## Quick demo

```bash
git clone https://github.com/marcelogreen/advwireless.git
cd advwireless
docker compose up
```

Then open **http://localhost:5173**.

No internet required after the initial build. Full pipeline runs locally.

---
**The loop:**

1. The optimizer **proposes** a placement θ.
2. The adversary **attacks** it — searches the environmental
   perturbation space ξ to maximize the adversarial loss
   `L(θ, ξ) = α·P_out + β·τ_99 − γ·SNR_5`.
3. The simulator **scores** the placement under that worst case.
4. The optimizer **updates** its Gaussian process model and
   picks the next candidate.

Repeat ~50 times. The final placement minimizes the maximum loss
an adversary can inflict.

---
---

## Running it locally

### Option 1: Docker (recommended)

```bash
docker compose up
```

Brings up the FastAPI backend on `:8000` and the React frontend on `:5173`.

### Option 2: Manual

**Backend:**
```bash
cd api
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

**Frontend:**
```bash
cd web
npm install
npm run dev
```

**Streamlit alternative** (if you just want the workbench without the tour):
```bash
cd studio
streamlit run app.py
```

### Option 3: CLI only

If you just want to run the agents and see the numbers:

```bash
cd wireless_stress_test
python main.py             # full 5-seed evaluation (~10 min)
python main.py --quick     # smoke test (~20 sec)
```

---

## Deployment

**Frontend (Vercel):**
1. Connect the `web/` directory as the project root.
2. Set `VITE_API_BASE` to your Render API URL.
3. Deploy.

**Backend (Render):**
1. Connect the repo. Set root directory to `api/`.
2. Build command: `pip install -r requirements.txt`.
3. Start command: `uvicorn main:app --host 0.0.0.0 --port $PORT`.
4. Set `CORS_ORIGINS` to your Vercel URL.

**Note:** Render's free tier spins down after 15 min idle. First request
after sleep takes ~30 seconds to wake. Hit the URL once before a live demo.

---

## Technical details

### Models and algorithms

| Component | Implementation | Library |
|-----------|----------------|---------|
| Adversarial agent | CMA-ES (evolution strategy) | `pycma` + NumPy REINFORCE fallback |
| Placement optimizer | Bayesian optimization with Matérn-5/2 GP | BoTorch + `scikit-learn` fallback |
| Path loss | Okumura-Hata empirical urban model | custom |
| Fading | Rayleigh + log-normal shadowing (σ=8 dB) | custom |
| Interference | Gaussian-mixture burst process | custom |
| Atmospheric effects | NOAA Kp-index parameterization | custom |

### Custom work vs. off-the-shelf

**Custom-built for this project:**
- The simulation environment (terrain generator, radio physics, interference model)
- The adversarial loss formulation `L = α·P_out + β·τ_99 − γ·SNR_5`
- The decoupled minimax architecture (fast inner random search during BO, final CMA-ES pass)
- Evaluation harness and baselines
- The two user interfaces (Streamlit and React)

**Standard library use:**
- `pycma` for CMA-ES (Hansen reference implementation)
- `scikit-learn` and BoTorch for Gaussian processes and Expected Improvement acquisition
- FastAPI, React, Tailwind, Framer Motion for the web stack

### Design decisions worth noting

- **Why CMA-ES instead of PPO:** PPO's value function failed to stabilize because the
  simulation has stochastic fading in every evaluation. CMA-ES averages noise
  across a population and requires no gradient, so it converges reliably on
  this black-box objective.


- **Why synthetic terrain:** Real terrain data (OSM, USGS) adds external
  dependencies and runtime variance. A zone-based synthetic generator gives
  reproducible, structurally realistic environments.

---

## Results

Across 5 random seeds, 200 held-out adversarial scenarios, matched compute budget:

| Method | SNR₅ (dB) | Outage rate | Fragility gap |
|--------|-----------|-------------|---------------|
| Static heuristic | −38 ± 7 | 0.74 | 0.81 |
| Monte Carlo random | −41 ± 7 | 0.79 | 0.80 |
| **Agentic minimax (this project)** | **−28 ± 4** | **0.51** | **0.42** |

The agentic approach cuts outage rate and fragility gap roughly in half
compared to standard tools, with lower variance across seeds.

See [docs/report.pdf](docs/report.pdf) for the full write-up.

---

## Roadmap

- [ ] Full nested CMA-ES inside every BO iteration (higher robustness, ~50× compute)
- [ ] Real terrain via OpenStreetMap integration (optional, off by default)
- [ ] Multi-antenna cooperative placement
- [ ] LEO satellite constellation variant (same math, different physics)
- [ ] LLM-based co-pilot that explains *why* a placement failed

---

## Academic context

Term project for **CPSC 7760 — Industrial AI Applications**, Yale, Spring 2026.

**Author:** Marcelo Green



---
