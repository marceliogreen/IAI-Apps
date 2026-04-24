from __future__ import annotations

from fastapi import APIRouter, HTTPException

from api.models import Scenario
from api.services import runner


router = APIRouter(prefix="/api", tags=["scenarios"])


@router.get("/scenarios", response_model=list[Scenario], summary="List cached scenarios")
def scenarios() -> list[Scenario]:
    """Return all cached studio scenarios loaded from .json + .npy pairs."""
    try:
        return [Scenario.model_validate(item) for item in runner.load_cached_scenarios()]
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to load cached scenarios: {exc}") from exc


@router.get("/scenarios/{name}", response_model=Scenario, summary="Get one cached scenario")
def scenario(name: str) -> Scenario:
    """Return one cached scenario by name."""
    try:
        data = runner.load_cached_scenario(name)
        return Scenario.model_validate(data)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to load scenario '{name}': {exc}") from exc
