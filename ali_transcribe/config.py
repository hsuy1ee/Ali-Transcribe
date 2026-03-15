from __future__ import annotations

import json
from dataclasses import dataclass, asdict
from pathlib import Path


DEFAULT_CONFIG_PATH = Path("config.json")


@dataclass
class AppConfig:
    api_key: str = "YOUR_DASHSCOPE_API_KEY"
    hotkey: str = "caps lock"
    hold_threshold_ms: int = 300
    sample_rate: int = 16000
    indicator_enabled: bool = True
    retry_times: int = 1
    bypass_proxy: bool = True


class ConfigManager:
    def __init__(self, path: Path = DEFAULT_CONFIG_PATH) -> None:
        self.path = path

    def load(self) -> AppConfig:
        if not self.path.exists():
            cfg = AppConfig()
            self.save(cfg)
            return cfg

        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            backup = self.path.with_suffix(".broken.json")
            self.path.rename(backup)
            cfg = AppConfig()
            self.save(cfg)
            return cfg

        return AppConfig(
            api_key=str(data.get("api_key", AppConfig.api_key)),
            hotkey=str(data.get("hotkey", AppConfig.hotkey)).lower(),
            hold_threshold_ms=int(data.get("hold_threshold_ms", AppConfig.hold_threshold_ms)),
            sample_rate=int(data.get("sample_rate", AppConfig.sample_rate)),
            indicator_enabled=bool(data.get("indicator_enabled", AppConfig.indicator_enabled)),
            retry_times=max(0, int(data.get("retry_times", AppConfig.retry_times))),
            bypass_proxy=bool(data.get("bypass_proxy", AppConfig.bypass_proxy)),
        )

    def save(self, cfg: AppConfig) -> None:
        self.path.write_text(
            json.dumps(asdict(cfg), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
