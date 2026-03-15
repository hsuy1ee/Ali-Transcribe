from __future__ import annotations

import ctypes

try:
    from win10toast import ToastNotifier
except Exception:  # pragma: no cover
    ToastNotifier = None


class Notifier:
    def __init__(self) -> None:
        self._toaster = ToastNotifier() if ToastNotifier else None

    def notify(self, title: str, message: str, duration: int = 3) -> None:
        if self._toaster:
            try:
                # Use non-threaded mode so exceptions are caught here and can fallback to console.
                self._toaster.show_toast(title, message, duration=duration, threaded=False)
                return
            except Exception:
                pass
        print(f"[{title}] {message}")

    def notify_error(self, title: str, message: str) -> None:
        try:
            ctypes.windll.user32.MessageBoxW(0, str(message), str(title), 0x10)
        except Exception:
            self.notify(title, message, duration=5)
