"""
WebSocket route for real-time generation progress streaming.
"""

import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from ...engine.streaming import stream_manager

logger = logging.getLogger(__name__)
router = APIRouter(tags=["websocket"])


@router.websocket("/ws/stream")
async def websocket_stream(websocket: WebSocket):
    """WebSocket endpoint for real-time generation progress.

    Events sent to client:
    - connected: Connection established
    - generation_start: Generation began
    - generation_progress: Step-by-step progress updates
    - generation_complete: Generation finished successfully
    - generation_error: Generation failed

    Example client usage:
        const ws = new WebSocket("ws://127.0.0.1:9721/ws/stream");
        ws.onmessage = (event) => {
            const data = JSON.parse(event.data);
            if (data.type === "generation_progress") {
                updateProgress(data.data.progress_percent);
            }
        };
    """
    await stream_manager.connect(websocket)
    try:
        while True:
            # Keep connection alive, listen for client messages
            data = await websocket.receive_text()
            # Client can send ping/pong or commands
            if data == "ping":
                await websocket.send_json({"type": "pong", "data": {}})
    except WebSocketDisconnect:
        stream_manager.disconnect(websocket)
    except Exception as e:
        logger.debug("WebSocket error: %s", e)
        stream_manager.disconnect(websocket)
