from __future__ import annotations

import time

import pyperclip
import keyboard


def inject_text(text: str) -> bool:
    value = text.strip()
    if not value:
        return False

    # Clipboard paste is faster and less error-prone than key-by-key simulation.
    try:
        pyperclip.copy(value)
        time.sleep(0.03)
        keyboard.send("ctrl+v")
        return True
    except Exception:
        return False
