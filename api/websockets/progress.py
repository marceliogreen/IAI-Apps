from __future__ import annotations

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from pydantic import ValidationError

from api.models import AttackRequest, AttackResponse, OptimizeRequest, OptimizeResponse
from api.services import runner


router = APIRouter(prefix="/api/ws", tags=["websockets"])


@router.websocket("/attack")
async def ws_attack(websocket: WebSocket) -> None:
    """Stream adversarial generation progress and final attack result over WebSocket."""
    await websocket.accept()
    try:
        payload = await websocket.receive_json()
        request = AttackRequest.model_validate(payload)

        progress_messages = []

        def on_generation(gen: int, best_loss: float, perturbation) -> None:
            progress_messages.append(
                {
                    "type": "generation",
                    "gen": gen,
                    "best_loss": best_loss,
                    "current_best_xi": perturbation.model_dump(),
                }
            )

        result = runner.run_attack(
            placement=request.placement,
            generations=request.generations,
            population=request.population,
            timeout_seconds=30.0,
            on_generation=on_generation,
        )
        for message in progress_messages:
            await websocket.send_json(message)
        response = AttackResponse.model_validate(result)
        await websocket.send_json({"type": "complete", "result": response.model_dump()})
    except ValidationError as exc:
        await websocket.send_json({"type": "error", "message": f"Invalid payload: {exc}"})
    except WebSocketDisconnect:
        return
    except Exception as exc:
        await websocket.send_json({"type": "error", "message": str(exc)})
    finally:
        await websocket.close()


@router.websocket("/optimize")
async def ws_optimize(websocket: WebSocket) -> None:
    """Stream optimizer candidate progress and final robust placement result over WebSocket."""
    await websocket.accept()
    try:
        payload = await websocket.receive_json()
        request = OptimizeRequest.model_validate(payload)

        progress_messages = []

        def on_candidate(n: int, placement, worst_case_loss: float) -> None:
            progress_messages.append(
                {
                    "type": "candidate",
                    "n": n,
                    "placement": placement.model_dump(),
                    "worst_case_loss": worst_case_loss,
                }
            )

        result = runner.run_optimize(
            n_init=request.n_init,
            n_iterations=request.n_iterations,
            timeout_seconds=60.0,
            on_candidate=on_candidate,
        )
        for message in progress_messages:
            await websocket.send_json(message)
        response = OptimizeResponse.model_validate(result)
        await websocket.send_json({"type": "complete", "result": response.model_dump()})
    except ValidationError as exc:
        await websocket.send_json({"type": "error", "message": f"Invalid payload: {exc}"})
    except WebSocketDisconnect:
        return
    except Exception as exc:
        await websocket.send_json({"type": "error", "message": str(exc)})
    finally:
        await websocket.close()
