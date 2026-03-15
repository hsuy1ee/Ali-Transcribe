from __future__ import annotations

import threading
import time
from pathlib import Path

from ali_transcribe.asr_engine import API_KEY_ERROR_MESSAGE, DashscopeASREngine, NO_SPEECH_MESSAGE
from ali_transcribe.audio_capture import AudioCapture
from ali_transcribe.config import AppConfig, ConfigManager
from ali_transcribe.hotkey_listener import HoldHotkeyListener
from ali_transcribe.network import apply_proxy_policy
from ali_transcribe.notifier import Notifier
from ali_transcribe.text_injector import inject_text
from ali_transcribe.tray import TrayController, open_config_file
from ali_transcribe.ui.indicator import RecordingIndicator


class AliTranscribeApp:
    def __init__(self) -> None:
        self._config_manager = ConfigManager()
        self.config = self._config_manager.load()
        apply_proxy_policy(self.config.bypass_proxy)

        self.notifier = Notifier()
        self.indicator = RecordingIndicator()

        self._audio: AudioCapture | None = None
        self._asr: DashscopeASREngine | None = None
        self._stream_thread: threading.Thread | None = None

        self._session_lock = threading.Lock()
        self._session_active = False
        self._shutdown_event = threading.Event()

        self._tray = TrayController(
            on_open_config=self.open_config,
            on_reload_config=self.reload_config,
            on_exit=self.shutdown,
        )

        self._hotkey = HoldHotkeyListener(
            hotkey=self.config.hotkey,
            hold_threshold_ms=self.config.hold_threshold_ms,
            on_hold_start=self.on_hold_start,
            on_hold_end=self.on_hold_end,
        )

    def run(self) -> None:
        self._hotkey.start()
        self._tray.start()
        self.notifier.notify("Ali-Transcribe", "已启动，长按 CapsLock 说话，松开上屏")
        while not self._shutdown_event.is_set():
            time.sleep(1.0)

    def reload_config(self) -> None:
        cfg = self._config_manager.load()
        self.config = cfg
        apply_proxy_policy(cfg.bypass_proxy)
        self._hotkey.stop()
        self._hotkey = HoldHotkeyListener(
            hotkey=cfg.hotkey,
            hold_threshold_ms=cfg.hold_threshold_ms,
            on_hold_start=self.on_hold_start,
            on_hold_end=self.on_hold_end,
        )
        self._hotkey.start()
        self.notifier.notify("Ali-Transcribe", "配置已重载")

    def open_config(self) -> None:
        path = Path(self._config_manager.path)
        if not path.exists():
            self._config_manager.save(self.config)
        open_config_file(path)

    def shutdown(self) -> None:
        self._shutdown_event.set()
        self._hotkey.stop()
        self._tray.stop()
        self.indicator.close()
        self._stop_session_if_needed()

    def on_hold_start(self) -> None:
        with self._session_lock:
            if self._session_active:
                return
            self._session_active = True

        if self.config.indicator_enabled:
            self.indicator.show()

        if not self.config.api_key or "YOUR_" in self.config.api_key:
            self.notifier.notify("Ali-Transcribe", "请先在 config.json 填写 DashScope API Key", duration=5)
            self._stop_session_if_needed()
            return

        try:
            self._asr = DashscopeASREngine(
                api_key=self.config.api_key,
                sample_rate=self.config.sample_rate,
                retry_times=self.config.retry_times,
            )
            self._asr.start_stream()
            self._audio = AudioCapture(sample_rate=self.config.sample_rate)
            self._audio.start()
            self._stream_thread = threading.Thread(target=self._stream_loop, daemon=True)
            self._stream_thread.start()
        except Exception as exc:
            self.notifier.notify("Ali-Transcribe", f"录音或识别启动失败: {exc}")
            self._stop_session_if_needed()

    def on_hold_end(self) -> None:
        if self.config.indicator_enabled:
            self.indicator.hide()

        with self._session_lock:
            if not self._session_active:
                return

        result_text = ""
        error = None

        try:
            if self._audio:
                self._audio.stop()
            if self._stream_thread and self._stream_thread.is_alive():
                self._stream_thread.join(timeout=1.5)
            if self._asr:
                result = self._asr.stop_stream()
                result_text = result.text
                error = result.error
        except Exception as exc:
            error = str(exc)

        self._stop_session_if_needed()

        if result_text:
            ok = inject_text(result_text)
            if not ok:
                self.notifier.notify("Ali-Transcribe", "文本注入失败，请检查目标窗口输入权限")
            return

        if error == NO_SPEECH_MESSAGE:
            self.notifier.notify("Ali-Transcribe", NO_SPEECH_MESSAGE)
            return

        if error:
            lower_error = error.lower()
            if (
                API_KEY_ERROR_MESSAGE in error
                or "unauthorized" in lower_error
                or "api-key is invalid" in lower_error
            ):
                self.notifier.notify("Ali-Transcribe", error, duration=5)
                return
            self.notifier.notify("Ali-Transcribe", f"识别失败: {error}")
            return

        self.notifier.notify("Ali-Transcribe", NO_SPEECH_MESSAGE)

    def _stream_loop(self) -> None:
        while True:
            with self._session_lock:
                if not self._session_active:
                    break
            if not self._audio or not self._asr:
                break
            chunk = self._audio.read_chunk(timeout=0.2)
            if not chunk:
                continue
            try:
                self._asr.push_audio(chunk)
            except Exception:
                break

    def _stop_session_if_needed(self) -> None:
        with self._session_lock:
            self._session_active = False

        if self._audio:
            try:
                self._audio.stop()
            except Exception:
                pass
        self._audio = None

        self._asr = None
        self._stream_thread = None

        if self.config.indicator_enabled:
            self.indicator.hide()
