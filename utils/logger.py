from __future__ import annotations

import logging
import sys
from datetime import datetime
from pathlib import Path

_REPORTS_DIR = Path(__file__).parent.parent / "reports"


class AppLogger:
    def __init__(self, name: str) -> None:
        log_dir = _REPORTS_DIR / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)

        self._logger = logging.getLogger(name)
        self._logger.setLevel(logging.DEBUG)

        if not self._logger.handlers:
            fmt = logging.Formatter(
                "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
                datefmt="%Y-%m-%dT%H:%M:%S",
            )
            ch = logging.StreamHandler(sys.stdout)
            ch.setLevel(logging.INFO)
            ch.setFormatter(fmt)
            self._logger.addHandler(ch)

            log_file = log_dir / f"{name}_{datetime.now().strftime('%Y%m%d')}.log"
            fh = logging.FileHandler(log_file, encoding="utf-8")
            fh.setLevel(logging.DEBUG)
            fh.setFormatter(fmt)
            self._logger.addHandler(fh)

    def screenshot_on_failure(self, page, test_node_id: str) -> Path:
        screenshots_dir = _REPORTS_DIR / "screenshots"
        screenshots_dir.mkdir(parents=True, exist_ok=True)
        safe_name = test_node_id.replace("/", "_").replace("::", "__").replace(" ", "-")
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = screenshots_dir / f"FAIL__{safe_name}__{ts}.png"
        page.screenshot(path=str(path), full_page=True)
        self._logger.error("Screenshot saved: %s", path)
        return path

    def info(self, msg: str, *args, **kwargs) -> None:
        self._logger.info(msg, *args, **kwargs)

    def debug(self, msg: str, *args, **kwargs) -> None:
        self._logger.debug(msg, *args, **kwargs)

    def warning(self, msg: str, *args, **kwargs) -> None:
        self._logger.warning(msg, *args, **kwargs)

    def error(self, msg: str, *args, **kwargs) -> None:
        self._logger.error(msg, *args, **kwargs)
