from __future__ import annotations

import os
import threading
from pathlib import Path
from typing import Callable

import pystray
from PIL import Image, ImageDraw


class TrayController:
    def __init__(
        self,
        on_open_config: Callable[[], None],
        on_reload_config: Callable[[], None],
        on_exit: Callable[[], None],
    ) -> None:
        self._on_open_config = on_open_config
        self._on_reload_config = on_reload_config
        self._on_exit = on_exit
        self._icon: pystray.Icon | None = None
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        if self._icon:
            self._icon.stop()

    def _run(self) -> None:
        icon = pystray.Icon("Ali-Transcribe")
        icon.icon = _make_icon()
        icon.title = "Ali-Transcribe"
        icon.menu = pystray.Menu(
            pystray.MenuItem("配置", lambda icon, item: self._on_open_config()),
            pystray.MenuItem("重载配置", lambda icon, item: self._on_reload_config()),
            pystray.MenuItem("退出", lambda icon, item: self._on_exit()),
        )
        self._icon = icon
        icon.run()


def _make_icon() -> Image.Image:
    size = 64
    img = Image.new("RGB", (size, size), color=(34, 45, 60))
    draw = ImageDraw.Draw(img)
    draw.ellipse((12, 12, 52, 52), fill=(94, 179, 255))
    draw.rectangle((30, 18, 34, 46), fill=(34, 45, 60))
    return img


def open_config_file(config_path: Path) -> None:
    os.system(f'start "" notepad "{config_path}"')
