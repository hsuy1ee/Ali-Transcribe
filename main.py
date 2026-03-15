from __future__ import annotations

import logging
import sys
import threading
from logging.handlers import RotatingFileHandler
from pathlib import Path

from ali_transcribe.app import AliTranscribeApp

_LOGGER: logging.Logger | None = None
_LOGGER_LOCK = threading.Lock()


def _log_file_path() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent / "error.log"
    return Path(__file__).resolve().parent / "error.log"


def _exception_logger() -> logging.Logger:
    global _LOGGER
    if _LOGGER is not None:
        return _LOGGER

    with _LOGGER_LOCK:
        if _LOGGER is not None:
            return _LOGGER
        logger = logging.getLogger("ali_transcribe.unhandled")
        logger.setLevel(logging.ERROR)
        logger.propagate = False

        handler = RotatingFileHandler(
            _log_file_path(),
            maxBytes=5 * 1024 * 1024,
            backupCount=5,
            encoding="utf-8",
        )
        handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
        logger.addHandler(handler)
        _LOGGER = logger
        return logger


def _log_unhandled_exception(exc_type, exc_value, exc_tb) -> None:
    try:
        _exception_logger().error(
            "Unhandled exception",
            exc_info=(exc_type, exc_value, exc_tb),
        )
    except Exception:
        pass


def _thread_excepthook(args: threading.ExceptHookArgs) -> None:
    _log_unhandled_exception(args.exc_type, args.exc_value, args.exc_traceback)


def _install_exception_hooks() -> None:
    sys.excepthook = _log_unhandled_exception
    threading.excepthook = _thread_excepthook


def main() -> None:
    _install_exception_hooks()
    app = AliTranscribeApp()
    app.run()


if __name__ == "__main__":
    main()
