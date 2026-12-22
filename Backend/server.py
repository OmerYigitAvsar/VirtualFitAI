import argparse
import asyncio
import ipaddress
import os
import secrets
import time
from contextlib import suppress
from pathlib import Path

import uvicorn

from AI.engine import missing_weights
from Backend import access_code
from Backend.tailnet import NETWORK as TAILSCALE_NETWORK, TailnetUnavailable, tailnet_address

RUNTIME = Path(__file__).resolve().parents[1] / ".runtime"
LOCK_OFFSET = 1 << 20
TAILNET_CHECK_SECONDS, TAILNET_FAILURES = 30, 3


def _lock_byte(handle):
    # The locked byte lies past the content, so other processes can still read the owner id.
    handle.seek(LOCK_OFFSET)
    if os.name == "nt":
        import msvcrt
        msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
    else:
        import fcntl
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)


def acquire(path):
    """Take a lock that the operating system frees when this process ends for any reason."""
    handle = path.open("r+b" if path.exists() else "w+b", buffering=0)
    try:
        _lock_byte(handle)
    except OSError:
        handle.close()
        return None
    handle.seek(0)
    handle.truncate()
    handle.write(secrets.token_hex(16).encode())
    return handle


def release(handle, path):
    handle.close()
    with suppress(OSError):
        path.unlink(missing_ok=True)


def stop_requested(lock, stop):
    return stop.is_file() and stop.read_text(encoding="utf-8").strip() == lock.read_text(encoding="utf-8").strip()


def wait_for_tailnet(seconds, cancelled):
    deadline, shown = time.monotonic() + seconds, None
    while True:
        try:
            return tailnet_address()
        except TailnetUnavailable as error:
            if str(error) != shown:
                shown = str(error)
                print(f"Tailscale bekleniyor. {shown}", flush=True)
            if time.monotonic() >= deadline:
                raise
        for _ in range(6):
            if cancelled():
                return None
            time.sleep(.5)


async def run(host, port, lock, stop, tailscale=False):
    if tailscale:
        code = os.environ.get("VIRTUALFIT_TOKEN") or access_code.load_or_create()
        os.environ["VIRTUALFIT_TOKEN"] = code
        if not code.strip():
            raise ValueError("Tailscale çalıştırmasında sunucu erişim kodu boş bırakılamaz.")
        # The output of this mode goes to a log file, so it never contains the code.
        print(f"Tailscale ayarları\nIP {host}\nPort {port}\nErişim kodu için Scripts/show_access_code.bat dosyasını çalıştırın.", flush=True)
    elif not host.is_loopback:
        code = os.environ.setdefault("VIRTUALFIT_TOKEN", secrets.token_urlsafe(18))
        if not code.strip():
            raise ValueError("Yerel ağ çalıştırmasında sunucu erişim kodu boş bırakılamaz.")
        print(f"Telefon ayarları\nIP {host}\nPort {port}\nErişim kodu {code}", flush=True)
    else:
        print(f"VirtualFit AI yerel adresi http://{host}:{port}", flush=True)
    server = uvicorn.Server(uvicorn.Config(
        "Backend.main:app", host=str(host), port=port, workers=1,
        access_log=False, proxy_headers=False, timeout_keep_alive=5, limit_concurrency=32,
    ))
    lost = None

    async def watch_stop():
        while not server.should_exit:
            if stop_requested(lock, stop):
                server.should_exit = True
                return
            await asyncio.sleep(.5)

    async def watch_tailnet():
        nonlocal lost
        failures = 0
        while not server.should_exit:
            await asyncio.sleep(TAILNET_CHECK_SECONDS)
            try:
                current, reason = await asyncio.to_thread(tailnet_address), "Bilgisayarın Tailscale adresi değişti."
            except TailnetUnavailable as error:
                current, reason = None, str(error)
            failures = 0 if current == host else failures + 1
            if failures >= TAILNET_FAILURES:
                lost = reason
                server.should_exit = True

    watchers = [asyncio.create_task(watch_stop())]
    if tailscale:
        watchers.append(asyncio.create_task(watch_tailnet()))
    try:
        await server.serve()
        if not server.started:
            raise RuntimeError("Sunucu başlatılamadı.")
        if lost:
            raise TailnetUnavailable(lost)
    finally:
        for watcher in watchers:
            watcher.cancel()
            with suppress(asyncio.CancelledError):
                await watcher


def main():
    parser = argparse.ArgumentParser(description="VirtualFit AI yerel sunucusu")
    parser.add_argument("--host", type=ipaddress.IPv4Address)
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--tailscale", action="store_true", help="Bilgisayarın Tailscale adresinde çalış")
    parser.add_argument("--wait", type=int, default=0, help="Tailscale için beklenecek süre (saniye)")
    parser.add_argument("--stop", action="store_true")
    parser.add_argument("--show-code", action="store_true", help="Tailscale erişim kodunu göster")
    args = parser.parse_args()
    if args.show_code:
        print(access_code.load_or_create())
        return
    if not 1 <= args.port <= 65535:
        parser.error("Bağlantı noktası 1–65535 arasında olmalıdır.")
    if args.tailscale and args.host is not None:
        parser.error("Tailscale modunda adres Tailscale'den alınır. --host kullanmayın.")
    host = args.host or ipaddress.IPv4Address("127.0.0.1")
    if host in TAILSCALE_NETWORK:
        parser.error("Tailscale adresi için --tailscale seçeneğini kullanın.")
    local_networks = tuple(map(ipaddress.IPv4Network, ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")))
    if not host.is_loopback and not any(host in network for network in local_networks):
        parser.error("Sunucu için bilgisayarın yerel IPv4 adresini belirtin.")
    RUNTIME.mkdir(exist_ok=True)
    lock = RUNTIME / f"server-{args.port}.lock"
    stop = RUNTIME / f"server-{args.port}.stop"
    if args.stop:
        idle = acquire(lock) if lock.is_file() else None
        if idle:
            release(idle, lock)
        if idle or not lock.is_file():
            parser.error("Bu bağlantı noktasında çalışan proje sunucusu bulunamadı.")
        staged = stop.with_suffix(".part")
        staged.write_text(lock.read_text(encoding="utf-8"), encoding="utf-8")
        staged.replace(stop)
        print("Durdurma istendi. Çalışan model çağrısı tamamlanınca sunucu kapanır.")
        return
    missing = missing_weights()
    if missing:
        parser.error("Eksik ağırlıklar: " + ", ".join(missing))
    held = acquire(lock)
    if held is None:
        parser.error(f"{args.port} bağlantı noktasında bir proje sunucusu zaten çalışıyor.")
    try:
        stop.unlink(missing_ok=True)
        if args.tailscale:
            host = wait_for_tailnet(args.wait, lambda: stop_requested(lock, stop))
            if host is None:
                return
        asyncio.run(run(host, args.port, lock, stop, args.tailscale))
    except TailnetUnavailable as error:
        raise SystemExit(f"Tailscale sunucusu çalışmıyor. {error}") from None
    except KeyboardInterrupt:
        pass
    finally:
        stop.unlink(missing_ok=True)
        release(held, lock)


if __name__ == "__main__":
    main()
