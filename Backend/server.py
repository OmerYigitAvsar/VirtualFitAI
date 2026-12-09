import argparse
import asyncio
import ipaddress
import os
import secrets
from contextlib import suppress
from pathlib import Path

import uvicorn

from AI.engine import missing_weights

RUNTIME = Path(__file__).resolve().parents[1] / ".runtime"


async def run(args, lock, stop):
    if not args.host.is_loopback:
        code = os.environ.setdefault("VIRTUALFIT_TOKEN", secrets.token_urlsafe(18))
        if not code.strip():
            raise ValueError("Yerel ağ çalıştırmasında sunucu erişim kodu boş bırakılamaz.")
        print(f"Telefon ayarları\nIP {args.host}\nPort {args.port}\nErişim kodu {code}", flush=True)
    else:
        print(f"VirtualFit AI yerel adresi http://{args.host}:{args.port}", flush=True)
    stop.unlink(missing_ok=True)
    server = uvicorn.Server(uvicorn.Config(
        "Backend.main:app", host=str(args.host), port=args.port, workers=1,
        access_log=False, proxy_headers=False, timeout_keep_alive=5, limit_concurrency=32,
    ))

    async def monitor():
        while not server.should_exit:
            if stop.is_file() and stop.read_text(encoding="utf-8").strip() == lock.read_text(encoding="utf-8").strip():
                server.should_exit = True
                return
            await asyncio.sleep(.5)

    watcher = asyncio.create_task(monitor())
    try:
        await server.serve()
        if not server.started:
            raise RuntimeError("Sunucu başlatılamadı.")
    finally:
        watcher.cancel()
        with suppress(asyncio.CancelledError):
            await watcher


def main():
    parser = argparse.ArgumentParser(description="VirtualFit AI yerel sunucusu")
    parser.add_argument("--host", type=ipaddress.IPv4Address, default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--stop", action="store_true")
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("Bağlantı noktası 1–65535 arasında olmalıdır.")
    local_networks = tuple(map(ipaddress.IPv4Network, ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")))
    if not args.host.is_loopback and not any(args.host in network for network in local_networks):
        parser.error("Sunucu için bilgisayarın yerel IPv4 adresini belirtin.")
    RUNTIME.mkdir(exist_ok=True)
    lock = RUNTIME / f"server-{args.port}.lock"
    stop = RUNTIME / f"server-{args.port}.stop"
    if args.stop:
        if not lock.is_file():
            parser.error("Bu bağlantı noktasında çalışan proje sunucusu bulunamadı.")
        staged = stop.with_suffix(".part")
        staged.write_text(lock.read_text(encoding="utf-8"), encoding="utf-8")
        staged.replace(stop)
        print("Durdurma istendi. Çalışan model çağrısı tamamlanınca sunucu kapanır.")
        return
    missing = missing_weights()
    if missing:
        parser.error("Eksik ağırlıklar: " + ", ".join(missing))
    try:
        with lock.open("x", encoding="utf-8") as handle:
            handle.write(secrets.token_hex(16))
    except FileExistsError:
        parser.error(f"Sunucu kilidi var: {lock}. Önce çalışan sunucuyu durdurun.")
    try:
        asyncio.run(run(args, lock, stop))
    except KeyboardInterrupt:
        pass
    finally:
        stop.unlink(missing_ok=True)
        lock.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
