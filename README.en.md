[中文](./README.md) | [English](./README.en.md)

# Ali-Transcribe

Ali-Transcribe is a Windows push-to-talk speech-to-text tool. It runs in the background, starts recording when you hold a global hotkey, sends audio to Alibaba Cloud DashScope ASR when you release the key, and pastes the recognized text into the currently focused input field.

## Features

- Hold a hotkey to record and release to finish recognition
- Uses `Caps Lock` as the default global hotkey
- Preserves normal `Caps Lock` toggle behavior on a quick tap
- Streaming speech recognition based on DashScope `Recognition`
- One file-based retry when streaming recognition fails
- Injects recognized text into the active window through clipboard paste and `Ctrl+V`
- System tray menu for opening config, reloading config, and exiting
- Recording indicator dot and Windows notifications
- Local `config.json` configuration management
- PyInstaller build script for generating a single-file `exe`

## Use Cases

- Fast voice input in chat apps, editors, and form fields
- Desktop speech-to-text with a global hotkey workflow
- Windows users who want DashScope as the ASR backend

## Project Structure

```text
.
|-- main.py
|-- config.example.json
|-- build_exe.bat
|-- Ali-Transcribe.spec
`-- ali_transcribe/
    |-- app.py
    |-- asr_engine.py
    |-- audio_capture.py
    |-- config.py
    |-- hotkey_listener.py
    |-- network.py
    |-- notifier.py
    |-- text_injector.py
    |-- tray.py
    `-- ui/indicator.py
```

## Requirements

- Windows
- Python 3.10 or later
- A working microphone
- A DashScope API key

## Quick Start

1. Create and activate a virtual environment.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Create the config file:

```bash
copy config.example.json config.json
```

4. Edit `config.json` and set your `api_key`.
5. Run the app:

```bash
python main.py
```

After startup, the app stays in the system tray. By default, hold `Caps Lock` to speak and release it to insert the recognized text at the current cursor position.

## Configuration

`config.example.json`:

```json
{
  "api_key": "YOUR_DASHSCOPE_API_KEY",
  "hotkey": "caps lock",
  "hold_threshold_ms": 300,
  "sample_rate": 16000,
  "indicator_enabled": true,
  "retry_times": 1,
  "bypass_proxy": true
}
```

Field descriptions:

- `api_key`: DashScope API key
- `hotkey`: global hotkey, default is `caps lock`
- `hold_threshold_ms`: long-press threshold in milliseconds
- `sample_rate`: recording sample rate, default `16000`
- `indicator_enabled`: whether to show the floating recording indicator
- `retry_times`: retry count for file-based fallback recognition
- `bypass_proxy`: whether to bypass proxy settings for direct API access

## Build EXE

After installing dependencies, run:

```bash
build_exe.bat
```

The packaged executable will be generated at `dist/Ali-Transcribe.exe`.

## Notes

- The `keyboard` global hook may require administrator privileges on some Windows setups
- Startup or recording will fail if no microphone is available
- Text injection depends on clipboard access and `Ctrl+V`, so some restricted windows may block it
- The current implementation targets Windows desktop only, not macOS or Linux
