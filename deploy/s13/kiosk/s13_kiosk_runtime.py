"""WIP-9.3.2 kiosk adapter for the existing S13 dashboard."""
import importlib.util
import json
import os
import runpy
import sys
import threading
import time
from pathlib import Path
from http.server import ThreadingHTTPServer

ROOT = Path(os.environ.get("KIOSK_ROOT", "/opt/construction-opportunity-intelligence/deploy/s13/kiosk"))
LEGACY = Path(os.environ.get("KIOSK_LEGACY", "/usr/local/bin/s13_web_dashboard.py"))
PAGE_FILE = Path(os.environ.get("KIOSK_HTML", str(ROOT / "s13_kiosk_main.html")))
PORT = int(os.environ.get("KIOSK_PORT", "8899"))
REFRESH_SEC = int(os.environ.get("KIOSK_METRICS_TTL", "300"))
sys.path.insert(0, str(ROOT))
metrics_spec = importlib.util.spec_from_file_location("s13_kiosk_metrics", ROOT / "s13_kiosk_wip92_metrics.py")
metrics = importlib.util.module_from_spec(metrics_spec)
metrics_spec.loader.exec_module(metrics)
legacy = runpy.run_path(str(LEGACY), run_name="s13_dashboard_legacy")
module_globals = legacy["snapshot"].__globals__
module_globals["PAGE"] = PAGE_FILE.read_text(encoding="utf-8")
original_snapshot = module_globals["snapshot"]
_cache = {"at": 0.0, "value": None}
_lock = threading.Lock()
_cpu_previous = {}


def _per_core():
    global _cpu_previous
    now = {}
    result = []
    try:
        for line in Path("/proc/stat").read_text().splitlines():
            parts = line.split()
            if not parts or not parts[0].startswith("cpu") or parts[0] == "cpu":
                continue
            values = list(map(int, parts[1:]))
            total = sum(values)
            idle = values[3] + (values[4] if len(values) > 4 else 0)
            name = parts[0]
            now[name] = (total, idle)
            prev = _cpu_previous.get(name)
            result.append(0 if not prev or total <= prev[0] else round(100 * (1 - (idle-prev[1])/(total-prev[0])), 1))
        _cpu_previous = now
    except Exception:
        return []
    return result


def _snapshot():
    data = original_snapshot()
    started = time.monotonic()
    with _lock:
        if _cache["value"] is None or time.monotonic() - _cache["at"] >= REFRESH_SEC:
            _cache["value"] = metrics.collect_metrics()
            _cache["at"] = time.monotonic()
        data["wip92"] = _cache["value"]
    data["kiosk_query_duration_ms"] = round((time.monotonic()-started)*1000)
    data["system_status"] = {"state": "АКТИВНО"}
    data["runtime"] = {"documents": {"workers_running": None}, "autonomous": {"state": "UNKNOWN"}, "normalization": {"state": "UNKNOWN"}, "collector_ms": data["kiosk_query_duration_ms"]}
    data["cpu_detail"] = {"total": data.get("cpu"), "per": _per_core(), "freq_mhz": None}
    data["temperatures"] = {"package": data.get("temp"), "core_max": None, "per_core": None}
    mem = data.get("mem") or {}
    mem["swap"] = mem.get("swap_used")
    data["mem"] = mem
    gpu = data.get("gpu") or {}
    gpu.setdefault("model", "UNKNOWN")
    data["gpu"] = gpu
    return data


module_globals["snapshot"] = _snapshot

class KioskHandler(legacy["H"]):
    def do_GET(self):
        if self.path.split("?", 1)[0] == "/internal/refresh-analytics":
            with _lock:
                _cache["at"] = 0.0
                _cache["value"] = None
            metrics._CACHE.update({"at": 0, "data": None})
            backlog_globals = getattr(metrics._recovery_backlog, "__globals__", {})
            if isinstance(backlog_globals.get("_CACHE"), dict):
                backlog_globals["_CACHE"].update({"at": 0, "data": None})
            self.path = "/api/metrics"
        super().do_GET()

legacy["cpu_busy"]()
threading.Thread(target=legacy["_daily_loop"], daemon=True).start()
ThreadingHTTPServer((os.environ.get("KIOSK_BIND", "127.0.0.1"), PORT), KioskHandler).serve_forever()