"""WebSocket endpoint — streams agent activity to the client."""

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.api.security import signed_in
from app.communication.schemas import BusEvent, EventType
from app.orchestration.master_orchestrator import MasterOrchestrator

router = APIRouter()


@router.websocket("/ws/{trace_id}")
async def decision_stream(websocket: WebSocket, trace_id: str) -> None:
    """Replays everything that has happened so far, then streams live until the decision ends."""
    if not signed_in(websocket):
        await websocket.close(code=4401, reason="Sign in first")
        return
    orchestrator: MasterOrchestrator = websocket.app.state.orchestrator
    await websocket.accept()
    try:
        if not orchestrator.bus.has(trace_id):
            # Nothing in memory: an unknown id, or a decision from before the last restart
            decision = await orchestrator.store.get(trace_id)
            if decision is None or decision.status not in ("processing", "awaiting_human"):
                kind = EventType.DECISION_STORED if decision else EventType.ERROR
                payload = (
                    {"status": decision.status} if decision else {"message": "Decision not found"}
                )
                event = BusEvent(trace_id=trace_id, event_type=kind, payload=payload)
                await websocket.send_json(event.model_dump(mode="json"))
                await websocket.close()
                return
        async for event in orchestrator.bus.subscribe(trace_id):
            await websocket.send_json(event.model_dump(mode="json"))
        await websocket.close()
    except WebSocketDisconnect:
        pass
