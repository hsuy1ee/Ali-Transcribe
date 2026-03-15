from __future__ import annotations

import ctypes
import queue
import threading
import tkinter as tk


class POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


class RECT(ctypes.Structure):
    _fields_ = [
        ("left", ctypes.c_long),
        ("top", ctypes.c_long),
        ("right", ctypes.c_long),
        ("bottom", ctypes.c_long),
    ]


class GUITHREADINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", ctypes.c_uint),
        ("flags", ctypes.c_uint),
        ("hwndActive", ctypes.c_void_p),
        ("hwndFocus", ctypes.c_void_p),
        ("hwndCapture", ctypes.c_void_p),
        ("hwndMenuOwner", ctypes.c_void_p),
        ("hwndMoveSize", ctypes.c_void_p),
        ("hwndCaret", ctypes.c_void_p),
        ("rcCaret", RECT),
    ]


class RecordingIndicator:
    def __init__(self) -> None:
        self._queue: queue.Queue[str] = queue.Queue()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def show(self) -> None:
        self._queue.put("show")

    def hide(self) -> None:
        self._queue.put("hide")

    def close(self) -> None:
        self._queue.put("close")

    def _run(self) -> None:
        root = tk.Tk()
        root.overrideredirect(True)
        root.attributes("-topmost", True)
        root.attributes("-alpha", 0.85)
        root.configure(bg="#87ceeb")

        width, height = 18, 18
        x, y = self._fallback_position()
        root.geometry(f"{width}x{height}+{x}+{y}")
        root.withdraw()
        visible = False

        def poll() -> None:
            nonlocal visible
            try:
                action = self._queue.get_nowait()
            except queue.Empty:
                if visible:
                    x1, y1 = self._current_position(width, height)
                    root.geometry(f"{width}x{height}+{x1}+{y1}")
                root.after(40, poll)
                return

            if action == "show":
                visible = True
                x1, y1 = self._current_position(width, height)
                root.geometry(f"{width}x{height}+{x1}+{y1}")
                root.deiconify()
            elif action == "hide":
                visible = False
                root.withdraw()
            elif action == "close":
                root.destroy()
                return
            root.after(40, poll)

        root.after(40, poll)
        root.mainloop()

    def _current_position(self, width: int, height: int) -> tuple[int, int]:
        caret = self._caret_position()
        if caret is not None:
            x, y = caret
            return max(0, x + 12), max(0, y - 8)
        x, y = self._fallback_position()
        return max(0, x + 12), max(0, y + 12)

    def _caret_position(self) -> tuple[int, int] | None:
        user32 = ctypes.windll.user32
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return None

        thread_id = user32.GetWindowThreadProcessId(hwnd, None)
        gui = GUITHREADINFO()
        gui.cbSize = ctypes.sizeof(GUITHREADINFO)
        ok = user32.GetGUIThreadInfo(thread_id, ctypes.byref(gui))
        if not ok or not gui.hwndCaret:
            return None

        pt = POINT(gui.rcCaret.left, gui.rcCaret.top)
        if not user32.ClientToScreen(gui.hwndCaret, ctypes.byref(pt)):
            return None
        return int(pt.x), int(pt.y)

    def _fallback_position(self) -> tuple[int, int]:
        pt = POINT()
        user32 = ctypes.windll.user32
        if user32.GetCursorPos(ctypes.byref(pt)):
            return int(pt.x), int(pt.y)
        return 80, 80
