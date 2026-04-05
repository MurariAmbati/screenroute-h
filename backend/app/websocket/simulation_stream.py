# made by murari ambati
"""WebSocket endpoint for real-time simulation streaming."""

import json

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from backend.app.core.logging import logger

router = APIRouter()


class SimulationStreamManager:
    """Manages active WebSocket connections for simulation result streaming."""

    def __init__(self):
        self.active_connections: dict[str, WebSocket] = {}

    async def connect(self, run_id: str, websocket: WebSocket):
        await websocket.accept()
        self.active_connections[run_id] = websocket
        logger.info("WebSocket connected for simulation run %s", run_id)

    def disconnect(self, run_id: str):
        self.active_connections.pop(run_id, None)
        logger.info("WebSocket disconnected for simulation run %s", run_id)

    async def send_progress(self, run_id: str, data: dict):
        ws = self.active_connections.get(run_id)
        if ws:
            await ws.send_json(data)

    async def send_result(self, run_id: str, result: dict):
        ws = self.active_connections.get(run_id)
        if ws:
            await ws.send_json({"type": "result", "data": result})


stream_manager = SimulationStreamManager()


@router.websocket("/simulation/{run_id}")
async def simulation_stream(websocket: WebSocket, run_id: str):
    """Stream Monte Carlo simulation progress and results in real-time."""
    await stream_manager.connect(run_id, websocket)
    try:
        while True:
            # Keep connection alive; results pushed from Celery worker
            data = await websocket.receive_text()
            msg = json.loads(data)
            if msg.get("type") == "ping":
                await websocket.send_json({"type": "pong"})
    except WebSocketDisconnect:
        stream_manager.disconnect(run_id)
