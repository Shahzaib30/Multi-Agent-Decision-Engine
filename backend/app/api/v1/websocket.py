"""WebSocket endpoint — streams real-time agent activity to the client."""

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

router = APIRouter()


@router.websocket("/ws/{trace_id}")
async def decision_stream(websocket: WebSocket, trace_id: str):
    """
    Client connects here after POSTing to /decisions/.
    The orchestrator pushes agent events via Redis Pub/Sub;
    this endpoint forwards them to the connected browser.
    """
    await websocket.accept()
    try:
        # TODO: subscribe to Redis channel f"decision:{trace_id}"
        # TODO: forward each message as JSON to the WebSocket
        await websocket.send_json({"event": "connected", "trace_id": trace_id})
        while True:
            # placeholder keep-alive
            data = await websocket.receive_text()
            await websocket.send_json({"event": "echo", "data": data})
    except WebSocketDisconnect:
        pass
