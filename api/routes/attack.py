from __future__ import annotations

from fastapi import APIRouter, HTTPException

from api.models import AttackRequest, AttackResponse
from api.services import runner


router = APIRouter(prefix="/api", tags=["attack"])


@router.post("/attack", response_model=AttackResponse, summary="Run short adversarial attack")
def attack(request: AttackRequest) -> AttackResponse:
    """Run synchronous adversarial search and return the worst-case perturbation and resulting grid."""
    try:
        result = runner.run_attack(
            placement=request.placement,
            generations=request.generations,
            population=request.population,
            timeout_seconds=30.0,
        )
        return AttackResponse.model_validate(result)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to run adversarial attack: {exc}") from exc
