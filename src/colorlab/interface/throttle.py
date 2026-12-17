"""Leading + trailing-edge event throttler for smooth Tkinter/Matplotlib updates.

Ensures mouse-motion events never backlog Tk's event loop while always
delivering the final resting cursor coordinate cleanly.
"""

from __future__ import annotations

import time
from typing import Any, Callable


class MotionThrottle:
    """Coalesce rapid cursor updates to a target interval (default ~33 ms / 30 FPS)."""

    def __init__(
        self,
        schedule_fn: Callable[[int, Callable[[], None]], Any],
        cancel_fn: Callable[[Any], None],
        callback: Callable[[Any], None],
        interval_ms: int = 33,
    ) -> None:
        self._schedule = schedule_fn
        self._cancel = cancel_fn
        self._callback = callback
        self._interval_s = max(1, int(interval_ms)) / 1000.0
        self._last_fire: float = 0.0
        self._pending_payload: Any = None
        self._has_pending: bool = False
        self._after_id: Any = None

    def submit(self, payload: Any) -> None:
        """Submit a new cursor payload; fires immediately if interval elapsed, else coalesces."""
        now = time.monotonic()
        elapsed = now - self._last_fire
        if elapsed >= self._interval_s and self._after_id is None:
            self._last_fire = now
            self._has_pending = False
            self._callback(payload)
            return

        self._pending_payload = payload
        self._has_pending = True
        if self._after_id is None:
            delay_ms = max(1, int((self._interval_s - elapsed) * 1000.0))
            self._after_id = self._schedule(delay_ms, self._flush)

    def _flush(self) -> None:
        self._after_id = None
        if not self._has_pending:
            return
        payload = self._pending_payload
        self._pending_payload = None
        self._has_pending = False
        self._last_fire = time.monotonic()
        self._callback(payload)

    def cancel(self) -> None:
        """Cancel any scheduled trailing update."""
        if self._after_id is not None:
            try:
                self._cancel(self._after_id)
            except Exception:
                pass
            self._after_id = None
        self._has_pending = False
        self._pending_payload = None
