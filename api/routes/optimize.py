from __future__ import annotations

from fastapi import APIRouter, HTTPException

from api.models import OptimizeRequest, OptimizeResponse
from api.services import runner


router = APIRouter(prefix="/api", tags=["optimize"])


@router.post("/optimize", response_model=OptimizeResponse, summary="Run short robust placement optimization")
def optimize(request: OptimizeRequest) -> OptimizeResponse:
    """Run short robust placement optimization and return the best candidate found."""
    try:
        result = runner.run_optimize(
            n_init=request.n_init,
            n_iterations=request.n_iterations,
            timeout_seconds=60.0,
        )
        return OptimizeResponse.model_validate(result)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to optimize placement: {exc}") from exc
