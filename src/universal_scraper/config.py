from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

import yaml


Mode = Literal["static", "dynamic"]


@dataclass(frozen=True)
class DelayConfig:
    min_seconds: float = 0.8
    max_seconds: float = 2.4


@dataclass(frozen=True)
class HttpConfig:
    timeout_seconds: float = 30
    user_agent: str = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/123.0.0.0 Safari/537.36"
    )


@dataclass(frozen=True)
class TargetConfig:
    name: str
    mode: Mode
    url: str
    selectors: dict[str, str]


@dataclass(frozen=True)
class AppConfig:
    logging_level: str
    http: HttpConfig
    delay: DelayConfig
    targets: list[TargetConfig]


def _get(d: dict[str, Any], key: str, default: Any) -> Any:
    v = d.get(key, default)
    return default if v is None else v


def load_config(path: Path) -> AppConfig:
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}

    logging_cfg = raw.get("logging", {}) or {}
    http_cfg = raw.get("http", {}) or {}
    behavior_cfg = raw.get("behavior", {}) or {}
    delay_cfg = behavior_cfg.get("random_delay_seconds", {}) or {}

    targets_raw = raw.get("targets", []) or []
    targets: list[TargetConfig] = []
    for t in targets_raw:
        mode = _get(t, "mode", "static")
        if mode not in ("static", "dynamic"):
            raise ValueError(f"Invalid target mode: {mode!r} (expected 'static'|'dynamic')")
        targets.append(
            TargetConfig(
                name=str(_get(t, "name", "target")),
                mode=mode,  # type: ignore[assignment]
                url=str(_get(t, "url", "")),
                selectors=dict(_get(t, "selectors", {})),
            )
        )

    return AppConfig(
        logging_level=str(_get(logging_cfg, "level", "INFO")).upper(),
        http=HttpConfig(
            timeout_seconds=float(_get(http_cfg, "timeout_seconds", 30)),
            user_agent=str(_get(http_cfg, "user_agent", HttpConfig().user_agent)),
        ),
        delay=DelayConfig(
            min_seconds=float(_get(delay_cfg, "min", 0.8)),
            max_seconds=float(_get(delay_cfg, "max", 2.4)),
        ),
        targets=targets,
    )
