from __future__ import annotations

import ast
import os
import tempfile
import threading
import time
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import dashscope

try:
    from dashscope.audio.asr import Recognition, RecognitionCallback, RecognitionResult
except Exception as exc:  # pragma: no cover
    raise RuntimeError(
        "dashscope SDK import failed. Please install latest dashscope package."
    ) from exc


END_PUNCTUATION = {"。", "！", "？", ".", "!", "?"}
NO_SPEECH_MESSAGE = "没有听清您说话，请按住后再说一次"
API_KEY_ERROR_MESSAGE = "API Key 无效或未授权，请检查 config.json 中的 api_key"
REALTIME_MODEL = "fun-asr-realtime"
RETRY_MODEL = "fun-asr-realtime"


@dataclass
class ASRResult:
    text: str
    ok: bool
    error: Optional[str] = None


class _StreamCallback(RecognitionCallback):
    def __init__(self) -> None:
        self._final_parts: list[str] = []
        self._last_error: Optional[str] = None
        self.done = threading.Event()

    def on_complete(self) -> None:
        self.done.set()

    def on_error(self, message) -> None:  # noqa: ANN001
        self._last_error = str(message)
        self.done.set()

    def on_event(self, result: RecognitionResult) -> None:
        sentence = result.get_sentence()
        if sentence and RecognitionResult.is_sentence_end(sentence):
            text = sentence.get("text", "")
            if text:
                self._final_parts.append(text)

    @property
    def text(self) -> str:
        return "".join(self._final_parts).strip()

    @property
    def error(self) -> Optional[str]:
        return self._last_error


class _NoopCallback(RecognitionCallback):
    def on_complete(self) -> None:
        return

    def on_error(self, message) -> None:  # noqa: ANN001
        return

    def on_event(self, result: RecognitionResult) -> None:
        return


class DashscopeASREngine:
    def __init__(
        self,
        api_key: str,
        sample_rate: int = 16000,
        retry_times: int = 1,
    ) -> None:
        self.api_key = api_key
        self.sample_rate = sample_rate
        self.retry_times = retry_times

        self._recognition: Optional[Recognition] = None
        self._callback: Optional[_StreamCallback] = None
        self._buffer = bytearray()
        self._lock = threading.Lock()

    def start_stream(self) -> None:
        with self._lock:
            dashscope.api_key = self.api_key
            self._buffer.clear()
            self._callback = _StreamCallback()
            self._recognition = Recognition(
                model=REALTIME_MODEL,
                format="pcm",
                sample_rate=self.sample_rate,
                callback=self._callback,
            )
            self._recognition.start()

    def push_audio(self, chunk: bytes) -> None:
        with self._lock:
            if not self._recognition:
                return
            self._buffer.extend(chunk)
            self._recognition.send_audio_frame(chunk)

    def stop_stream(self, timeout_sec: float = 2.5) -> ASRResult:
        with self._lock:
            recognition = self._recognition
            callback = self._callback
            raw_audio = bytes(self._buffer)
            self._recognition = None
            self._callback = None
            self._buffer.clear()

        if not recognition or not callback:
            return ASRResult(text="", ok=False, error="recognition not started")

        try:
            recognition.stop()
            callback.done.wait(timeout=timeout_sec)
            text = _post_process_text(callback.text)
            if text:
                return ASRResult(text=text, ok=True)

            if _looks_like_no_speech(raw_audio):
                return ASRResult(text="", ok=False, error=NO_SPEECH_MESSAGE)

            if callback.error:
                return self._retry_by_file(raw_audio, _normalize_error_message(callback.error))
            return ASRResult(text="", ok=False, error=NO_SPEECH_MESSAGE)
        except Exception as exc:
            return self._retry_by_file(raw_audio, _normalize_error_message(str(exc)))

    def _retry_by_file(self, pcm: bytes, reason: str) -> ASRResult:
        if not pcm or self.retry_times <= 0:
            return ASRResult(text="", ok=False, error=reason)

        dashscope.api_key = self.api_key
        last_error = reason
        for _ in range(self.retry_times):
            wav_path: Optional[Path] = None
            try:
                wav_path = _write_wav_temp(pcm, self.sample_rate)
                recognition = Recognition(
                    model=RETRY_MODEL,
                    callback=_NoopCallback(),
                    format="wav",
                    sample_rate=self.sample_rate,
                )
                result = recognition.call(str(wav_path))
                text = _extract_text_from_result(result)
                if text:
                    return ASRResult(text=_post_process_text(text), ok=True)
                err = _extract_error_from_result(result)
                if err:
                    if API_KEY_ERROR_MESSAGE in err:
                        return ASRResult(text="", ok=False, error=API_KEY_ERROR_MESSAGE)
                    last_error = err
            except Exception as exc:
                last_error = _normalize_error_message(str(exc))
                if API_KEY_ERROR_MESSAGE in last_error:
                    return ASRResult(text="", ok=False, error=API_KEY_ERROR_MESSAGE)
            finally:
                try:
                    if wav_path is not None:
                        wav_path.unlink(missing_ok=True)
                except Exception:
                    pass
            time.sleep(0.2)
        if _looks_like_no_speech(pcm):
            return ASRResult(text="", ok=False, error=NO_SPEECH_MESSAGE)
        return ASRResult(text="", ok=False, error=_normalize_error_message(f"识别失败，请重试（{last_error}）"))


def _write_wav_temp(pcm: bytes, sample_rate: int) -> Path:
    fd, path = tempfile.mkstemp(suffix=".wav", prefix="ali_transcribe_")
    os.close(fd)
    Path(path).unlink(missing_ok=True)
    wav_path = Path(path)
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm)
    return wav_path


def _extract_text_from_result(result) -> str:  # noqa: ANN001
    if result is None:
        return ""
    if hasattr(result, "get_sentence"):
        try:
            sentence = result.get_sentence()
            if isinstance(sentence, dict):
                return str(sentence.get("text", "")).strip()
        except Exception:
            pass
    if isinstance(result, dict):
        out = result.get("output", {})
        if isinstance(out, dict):
            sentence = out.get("sentence")
            if isinstance(sentence, dict):
                return str(sentence.get("text", "")).strip()
            if isinstance(sentence, list):
                parts = [str(item.get("text", "")).strip() for item in sentence if isinstance(item, dict)]
                return " ".join(part for part in parts if part).strip()
            sentences = out.get("sentences")
            if isinstance(sentences, list):
                parts = [str(item.get("text", "")).strip() for item in sentences if isinstance(item, dict)]
                return " ".join(part for part in parts if part).strip()
            text = out.get("text")
            if text:
                return str(text).strip()
    if isinstance(result, str):
        text = result.strip()
        if not text:
            return ""
        if text.startswith("{") and text.endswith("}"):
            parsed = _try_parse_error_payload(text)
            if isinstance(parsed, dict):
                out = parsed.get("output")
                if isinstance(out, dict):
                    sentence = out.get("sentence")
                    if isinstance(sentence, list):
                        parts = [str(item.get("text", "")).strip() for item in sentence if isinstance(item, dict)]
                        return " ".join(part for part in parts if part).strip()
                    if isinstance(sentence, dict):
                        return str(sentence.get("text", "")).strip()
                    plain = out.get("text")
                    if plain:
                        return str(plain).strip()
            return ""
        return text
    return ""


def _try_parse_error_payload(raw: str) -> dict | None:
    try:
        value = ast.literal_eval(raw)
        if isinstance(value, dict):
            return value
    except Exception:
        pass
    return None


def _extract_error_from_result(result) -> str | None:  # noqa: ANN001
    payload = None
    if isinstance(result, dict):
        payload = result
    elif isinstance(result, str):
        payload = _try_parse_error_payload(result.strip())

    if not isinstance(payload, dict):
        return None

    status_code = payload.get("status_code")
    code = payload.get("code")
    message = str(payload.get("message", "")).strip()
    if status_code == 401 or code == 401 or "unauthorized" in message.lower():
        return API_KEY_ERROR_MESSAGE
    if message:
        return _normalize_error_message(message)
    return None


def _normalize_error_message(message: str) -> str:
    raw = (message or "").strip()
    if not raw:
        return "识别失败，请稍后重试"

    payload = _try_parse_error_payload(raw)
    if isinstance(payload, dict):
        status_code = payload.get("status_code")
        code = payload.get("code")
        msg = str(payload.get("message", "")).strip()
        if status_code == 401 or code == 401 or "unauthorized" in msg.lower():
            return API_KEY_ERROR_MESSAGE
        if msg:
            return msg
        return "识别服务返回错误，请稍后重试"

    lower = raw.lower()
    if "unauthorized" in lower and "api-key" in lower:
        return API_KEY_ERROR_MESSAGE
    return raw


def _post_process_text(text: str) -> str:
    cleaned = " ".join(text.split())
    if not cleaned:
        return ""
    if cleaned[-1] not in END_PUNCTUATION:
        cleaned += "。"
    return cleaned


def _looks_like_no_speech(pcm: bytes) -> bool:
    # 16bit PCM mono: treat near-silent chunks as no speech.
    if not pcm or len(pcm) < 3200:
        return True
    try:
        import array

        samples = array.array("h")
        samples.frombytes(pcm[: (len(pcm) // 2) * 2])
        if not samples:
            return True
        avg = sum(abs(v) for v in samples) / len(samples)
        return avg < 120
    except Exception:
        return False
