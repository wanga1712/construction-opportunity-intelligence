"""WIP-9.3.2 kiosk adapter for the existing S13 dashboard."""
import importlib.util
import json
import os
import runpy
import sys
import threading
import time
import subprocess
import s13_kiosk_monitoring as monitoring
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
_cache = {"at": 0.0, "value": monitoring.load_last_snapshot()}
_lock = threading.Lock()
_refresh_lock = threading.Lock()
_cpu_previous = {}
_disk_previous = {}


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


def _disks():
    """Collect every physical block device using Linux sysfs and mounted filesystems."""
    global _disk_previous
    root=Path("/sys/block"); devices=[]; now={}
    try:
        mounts={}
        for line in Path("/proc/mounts").read_text().splitlines():
            parts=line.split()
            if len(parts)<3 or not parts[0].startswith("/dev/"): continue
            dev=parts[0].rsplit("/",1)[-1]
            while dev and dev[-1].isdigit(): dev=dev[:-1]
            if dev: mounts.setdefault(dev,[]).append((parts[1].replace("\\040"," "),parts[0]))
        for entry in sorted(root.iterdir()):
            name=entry.name
            if (entry/"partition").exists() or not (entry/"device").exists(): continue
            try:
                sectors=int((entry/"size").read_text().strip()); capacity=sectors*512
                model=(entry/"device/model").read_text().strip() if (entry/"device/model").exists() else "UNKNOWN"
                try:
                    full_model=subprocess.run(["lsblk","-dn","-o","MODEL","/dev/"+name],capture_output=True,text=True,timeout=2).stdout.strip()
                    if full_model: model=full_model
                except Exception: pass
                stat=list(map(int,(entry/"stat").read_text().split())); now[name]=(stat[2],stat[6],time.monotonic())
                prev=_disk_previous.get(name); elapsed=(now[name][2]-prev[2]) if prev else 0
                rbps=round((stat[2]-prev[0])*512/elapsed) if prev and elapsed>0 and stat[2]>=prev[0] else None
                wbps=round((stat[6]-prev[1])*512/elapsed) if prev and elapsed>0 and stat[6]>=prev[1] else None
                used=free=0; attached=mounts.get(name,[]); mount_names=[]
                for mp,source in attached:
                    mount_names.append(mp)
                    try:
                        v=os.statvfs(mp); used+=((v.f_blocks-v.f_bfree)*v.f_frsize); free+=(v.f_bavail*v.f_frsize)
                    except OSError: pass
                smart="UNKNOWN"; temp=None
                try:
                    out=subprocess.run(["smartctl","-A","/dev/"+name],capture_output=True,text=True,timeout=3).stdout
                    for line in out.splitlines():
                        low=line.lower()
                        if any(k in low for k in ("temperature_celsius","airflow_temperature_cel","temperature:")):
                            vals=[x for x in line.split() if x.isdigit()]
                            if vals: temp=int(vals[-1]); break
                    health=subprocess.run(["smartctl","-H","/dev/"+name],capture_output=True,text=True,timeout=3).stdout
                    if "PASSED" in health: smart="PASSED"
                    elif "FAILED" in health: smart="FAILED"
                except Exception: pass
                devices.append({"dev":"/dev/"+name,"model":model or "UNKNOWN","capacity_b":capacity,"used_b":used if attached else None,"free_b":free if attached else None,"mounts":mount_names or ["не смонтирован"],"smart":smart,"temp":temp,"read_bps":rbps,"write_bps":wbps})
            except (OSError,ValueError): continue
        _disk_previous=now
    except Exception:
        return []
    return devices


def _snapshot():
    # Keep browser refreshes on hardware-only functions. The legacy snapshot also
    # queries opportunities, pipeline and CRM status, which belongs to the timer.
    started = time.monotonic()
    data = {
        "host": __import__("socket").gethostname(),
        "time": time.strftime("%Y-%m-%d %H:%M:%S"),
        "cpu": legacy["cpu_busy"](),
        "temp": legacy["temp_c"](),
        "mem": legacy["mem"](),
        "gpu": legacy["gpu"](),
        "disks": _disks(),
    }
    with _lock:
        saved=monitoring.load_last_snapshot()
        if saved is not None:
            _cache["value"]=saved
            _cache["at"]=time.monotonic()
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
            if not _refresh_lock.acquire(blocking=False):
                self.send_error(409,"analytics refresh already running"); return
            try:
                outcome=monitoring.run_scheduled_refresh(metrics)
                saved=monitoring.load_last_snapshot()
                if saved is not None:
                    with _lock: _cache["value"]=saved; _cache["at"]=time.monotonic()
                body=json.dumps(outcome,ensure_ascii=False).encode("utf-8")
                self.send_response(200); self.send_header("Content-Type","application/json; charset=utf-8")
                self.send_header("Content-Length",str(len(body))); self.end_headers(); self.wfile.write(body)
            except Exception as exc:
                self.send_error(503,"analytics refresh failed: "+type(exc).__name__)
            finally:
                _refresh_lock.release()
            return
        super().do_GET()

def _refresh_analytics(reason):
    if not _refresh_lock.acquire(blocking=False):
        return False
    try:
        monitoring.run_immediate_refresh(metrics, reason=reason)
        saved = monitoring.load_last_snapshot()
        if saved is not None:
            with _lock:
                _cache["value"] = saved
                _cache["at"] = time.monotonic()
        return True
    except Exception as exc:
        print("KIOSK_ANALYTICS_REFRESH_FAILED", reason, type(exc).__name__, flush=True)
        return False
    finally:
        _refresh_lock.release()


def _refresh_after_start():
    _refresh_analytics("service_start")


def _resume_watchdog():
    previous_wall = time.time()
    previous_mono = time.monotonic()
    while True:
        time.sleep(20)
        current_wall = time.time()
        current_mono = time.monotonic()
        if monitoring.resume_gap_detected(previous_wall, previous_mono, current_wall, current_mono):
            _refresh_analytics("system_resume")
        previous_wall, previous_mono = current_wall, current_mono


legacy["cpu_busy"]()
threading.Thread(target=legacy["_daily_loop"], daemon=True).start()
threading.Thread(target=_refresh_after_start, daemon=True).start()
threading.Thread(target=_resume_watchdog, daemon=True).start()
ThreadingHTTPServer((os.environ.get("KIOSK_BIND", "127.0.0.1"), PORT), KioskHandler).serve_forever()
