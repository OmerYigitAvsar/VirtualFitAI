"""Keeps one Tailscale server running. Windows Task Scheduler starts this at logon."""
import argparse
import logging
import os
import subprocess
import sys
import time
from logging.handlers import RotatingFileHandler
from pathlib import Path

from Backend.server import RUNTIME, acquire, release

ROOT = Path(__file__).resolve().parents[1]
FIRST_DELAY, LONGEST_DELAY, STABLE_AFTER = 10, 300, 600


def run_server(port, log):
    # python.exe, unlike pythonw.exe, matches the existing firewall rule of the project.
    python = Path(sys.executable).with_name("python.exe")
    environment = {
        "VIRTUALFIT_DEVICE": "rocm", "TORCH_ROCM_AOTRITON_ENABLE_EXPERIMENTAL": "1",
        "VIRTUALFIT_STEPS": "30", "VIRTUALFIT_RETRY_STEPS": "30",
        **os.environ, "PYTHONUTF8": "1", "PYTHONUNBUFFERED": "1",
    }
    with subprocess.Popen(
        [str(python), "-m", "Backend.server", "--tailscale", "--wait", "120", "--port", str(port)],
        cwd=ROOT, env=environment, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, encoding="utf-8", errors="replace", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    ) as process:
        for line in process.stdout:
            if line.strip():
                log.info(line.rstrip())
    return process.returncode


def pause(seconds, stop):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if stop.exists():
            return True
        time.sleep(1)
    return stop.exists()


def supervise(port):
    RUNTIME.mkdir(exist_ok=True)
    lock, stop = RUNTIME / "autostart.lock", RUNTIME / "autostart.stop"
    held = acquire(lock)
    if held is None:
        return 0
    log = logging.getLogger("virtualfit.autostart")
    handler = RotatingFileHandler(RUNTIME / "autostart.log", maxBytes=1_000_000, backupCount=3, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(message)s"))
    log.addHandler(handler)
    log.setLevel(logging.INFO)
    log.propagate = False
    stop.unlink(missing_ok=True)
    delay = FIRST_DELAY
    try:
        while True:
            log.info("Sunucu başlatılıyor.")
            started = time.monotonic()
            code = run_server(port, log)
            if code == 0 or stop.exists():
                log.info("Sunucu isteğe bağlı olarak durduruldu.")
                return 0
            if time.monotonic() - started > STABLE_AFTER:
                delay = FIRST_DELAY
            log.error("Sunucu beklenmedik şekilde kapandı (kod %s). %s saniye sonra yeniden denenecek.", code, delay)
            if pause(delay, stop):
                log.info("Otomatik başlatma durduruldu.")
                return 0
            delay = min(delay * 2, LONGEST_DELAY)
    except Exception:
        log.exception("Otomatik başlatma durdu.")
        return 1
    finally:
        log.removeHandler(handler)
        handler.close()
        stop.unlink(missing_ok=True)
        release(held, lock)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="VirtualFit AI otomatik başlatma")
    parser.add_argument("--port", type=int, default=8000)
    raise SystemExit(supervise(parser.parse_args().port))
