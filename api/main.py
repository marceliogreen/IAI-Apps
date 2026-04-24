from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.config import settings
from api.routes.attack import router as attack_router
from api.routes.evaluate import router as evaluate_router
from api.routes.health import router as health_router
from api.routes.optimize import router as optimize_router
from api.routes.scenarios import router as scenarios_router
from api.services import runner
from api.websockets.progress import router as ws_router


app = FastAPI(title="Adversial Agentic Wireless Exploration API", version=settings.version)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(evaluate_router)
app.include_router(attack_router)
app.include_router(optimize_router)
app.include_router(scenarios_router)
app.include_router(ws_router)


@app.on_event("startup")
def on_startup() -> None:
    count = runner.cached_scenario_count()
    print(f"Adversial Agentic Wireless Exploration API ready on :{settings.port}")
    print(f"Cached scenarios found: {count}")
