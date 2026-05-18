"""
WebSocket streaming for real-time generation progress.

Provides real-time feedback to the frontend during audio generation,
including step progress, estimated time remaining, and partial results.
"""

import asyncio
import json
import logging
import time
from dataclasses import dataclass
from enum import Enum
from typing import Optional

from fastapi import WebSocket, WebSocketDisconnect

logger = logging.getLogger(__name__)


class StreamEventType(str, Enum):
    """WebSocket event types."""
    CONNECTED = "connected"
    GENERATION_START = "generation_start"
    GENERATION_PROGRESS = "generation_progress"
    GENERATION_COMPLETE = "generation_complete"
    GENERATION_ERROR = "generation_error"
    STATUS_UPDATE = "status_update"


@dataclass
class GenerationProgress:
    """Progress data for a generation task."""
    task_id: str
    current_step: int
    total_steps: int
    elapsed_seconds: float
    estimated_remaining_seconds: float
    progress_percent: float


class StreamManager:
    """Manages WebSocket connections and broadcasts generation progress."""

    def __init__(self):
        self._connections: set[WebSocket] = set()
        self._current_task: Optional[str] = None
        self._task_start_time: float = 0

    async def connect(self, websocket: WebSocket):
        """Accept a new WebSocket connection."""
        await websocket.accept()
        self._connections.add(websocket)
        await self._send(websocket, StreamEventType.CONNECTED, {
            "message": "Connected to OmniVoice stream",
            "active_connections": len(self._connections),
        })
        logger.debug("WebSocket client connected (%d total)", len(self._connections))

    def disconnect(self, websocket: WebSocket):
        """Remove a WebSocket connection."""
        self._connections.discard(websocket)
        logger.debug("WebSocket client disconnected (%d remaining)", len(self._connections))

    async def broadcast(self, event_type: StreamEventType, data: dict):
        """Broadcast an event to all connected clients."""
        disconnected = set()
        for ws in self._connections:
            try:
                await self._send(ws, event_type, data)
            except Exception:
                disconnected.add(ws)

        # Cleanup dead connections
        self._connections -= disconnected

    async def _send(self, websocket: WebSocket, event_type: StreamEventType, data: dict):
        """Send a typed event to a single client."""
        message = {
            "type": event_type.value,
            "timestamp": time.time(),
            "data": data,
        }
        await websocket.send_json(message)

    # ─── Generation lifecycle ───────────────────────────

    async def on_generation_start(self, task_id: str, text: str, total_steps: int):
        """Signal that generation has started."""
        self._current_task = task_id
        self._task_start_time = time.time()
        await self.broadcast(StreamEventType.GENERATION_START, {
            "task_id": task_id,
            "text_preview": text[:100],
            "total_steps": total_steps,
        })

    async def on_generation_step(self, task_id: str, step: int, total_steps: int):
        """Signal progress on a generation step."""
        elapsed = time.time() - self._task_start_time
        progress = step / total_steps if total_steps > 0 else 0

        # Estimate remaining time
        if step > 0:
            time_per_step = elapsed / step
            remaining = time_per_step * (total_steps - step)
        else:
            remaining = 0

        await self.broadcast(StreamEventType.GENERATION_PROGRESS, {
            "task_id": task_id,
            "current_step": step,
            "total_steps": total_steps,
            "progress_percent": round(progress * 100, 1),
            "elapsed_seconds": round(elapsed, 2),
            "estimated_remaining_seconds": round(remaining, 2),
        })

    async def on_generation_complete(
        self, task_id: str, duration_seconds: float, generation_time: float
    ):
        """Signal that generation is complete."""
        await self.broadcast(StreamEventType.GENERATION_COMPLETE, {
            "task_id": task_id,
            "audio_duration_seconds": round(duration_seconds, 2),
            "generation_time_seconds": round(generation_time, 2),
            "rtf": round(generation_time / duration_seconds, 4) if duration_seconds > 0 else 0,
        })
        self._current_task = None

    async def on_generation_error(self, task_id: str, error: str):
        """Signal a generation error."""
        await self.broadcast(StreamEventType.GENERATION_ERROR, {
            "task_id": task_id,
            "error": error,
        })
        self._current_task = None


# Global stream manager instance
stream_manager = StreamManager()
