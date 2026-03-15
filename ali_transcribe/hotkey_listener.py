from __future__ import annotations

import threading
import time
from typing import Callable, Optional

import keyboard


class HoldHotkeyListener:
    def __init__(
        self,
        hotkey: str,
        hold_threshold_ms: int,
        on_hold_start: Callable[[], None],
        on_hold_end: Callable[[], None],
    ) -> None:
        self.hotkey = hotkey
        self.hold_threshold = hold_threshold_ms / 1000.0
        self.on_hold_start = on_hold_start
        self.on_hold_end = on_hold_end

        self._lock = threading.Lock()
        self._pressed = False
        self._hold_active = False
        self._press_ts = 0.0
        self._timer: Optional[threading.Timer] = None
        self._hook = None

    def start(self) -> None:
        self._hook = keyboard.hook_key(self.hotkey, self._on_event, suppress=True)

    def stop(self) -> None:
        with self._lock:
            if self._timer:
                self._timer.cancel()
                self._timer = None
        if self._hook is not None:
            keyboard.unhook(self._hook)
            self._hook = None

    def _on_event(self, event) -> None:  # noqa: ANN001
        if event.event_type == "down":
            self._on_down()
        elif event.event_type == "up":
            self._on_up()

    def _on_down(self) -> None:
        with self._lock:
            if self._pressed:
                return
            self._pressed = True
            self._hold_active = False
            self._press_ts = time.monotonic()
            self._timer = threading.Timer(self.hold_threshold, self._activate_hold_if_still_pressed)
            self._timer.daemon = True
            self._timer.start()

    def _on_up(self) -> None:
        with self._lock:
            if not self._pressed:
                return
            self._pressed = False
            if self._timer:
                self._timer.cancel()
                self._timer = None
            hold_active = self._hold_active
            self._hold_active = False
            duration = time.monotonic() - self._press_ts

        if hold_active:
            threading.Thread(target=self.on_hold_end, daemon=True).start()
            return

        if duration < self.hold_threshold:
            keyboard.send(self.hotkey)

    def _activate_hold_if_still_pressed(self) -> None:
        with self._lock:
            if not self._pressed:
                return
            self._hold_active = True
        threading.Thread(target=self.on_hold_start, daemon=True).start()
