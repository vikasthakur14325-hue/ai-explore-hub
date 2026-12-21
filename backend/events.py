"""Lightweight async pub/sub broker for real-time Admin SSE notifications."""

from __future__ import annotations

import asyncio
import json
from datetime import datetime, timezone
from typing import Any, AsyncGenerator


class EventBroker:
    """In-memory Server-Sent Events broadcaster for connected admin clients."""

    def __init__(self) -> None:
        self._subscribers: set[asyncio.Queue[dict[str, Any]]] = set()
        self._lock = asyncio.Lock()

    async def subscribe(self) -> asyncio.Queue[dict[str, Any]]:
        queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue(maxsize=100)
        async with self._lock:
            self._subscribers.add(queue)
        return queue

    async def unsubscribe(self, queue: asyncio.Queue[dict[str, Any]]) -> None:
        async with self._lock:
            self._subscribers.discard(queue)

    async def publish(self, event_type: str, payload: dict[str, Any]) -> None:
        message = {
            "type": event_type,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "data": payload,
        }
        async with self._lock:
            dead: list[asyncio.Queue[dict[str, Any]]] = []
            for queue in self._subscribers:
                try:
                    queue.put_nowait(message)
                except asyncio.QueueFull:
                    try:
                        queue.get_nowait()
                        queue.put_nowait(message)
                    except (asyncio.QueueEmpty, asyncio.QueueFull):
                        dead.append(queue)
            for queue in dead:
                self._subscribers.discard(queue)

    @staticmethod
    def format_sse(message: dict[str, Any]) -> str:
        event_name = message.get("type", "message")
        data = json.dumps(message, ensure_ascii=False)
        return f"event: {event_name}\ndata: {data}\n\n"

    async def stream(self, queue: asyncio.Queue[dict[str, Any]]) -> AsyncGenerator[str, None]:
        # Send initial connected ping
        welcome = {
            "type": "connected",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "data": {"status": "online"},
        }
        yield self.format_sse(welcome)
        try:
            while True:
                try:
                    message = await asyncio.wait_for(queue.get(), timeout=15.0)
                    yield self.format_sse(message)
                except asyncio.TimeoutError:
                    # Keep-alive comment prevents idle proxy/browser timeouts
                    yield ": keep-alive\n\n"
        except asyncio.CancelledError:
            pass
        finally:
            await self.unsubscribe(queue)


broker = EventBroker()
