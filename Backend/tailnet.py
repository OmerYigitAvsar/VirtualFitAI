import ipaddress
import json
import shutil
import socket
import subprocess
import sys
from pathlib import Path

NETWORK = ipaddress.IPv4Network("100.64.0.0/10")
STATES = {
    "NeedsLogin": "Tailscale hesabına giriş yapılmamış.",
    "NeedsMachineAuth": "Bu bilgisayar Tailscale yönetim panelinde onay bekliyor.",
    "Stopped": "Tailscale bağlantısı kapalı.",
    "NoState": "Tailscale henüz başlamadı.",
    "Starting": "Tailscale bağlantısı kuruluyor.",
}


class TailnetUnavailable(RuntimeError):
    pass


def find_cli():
    if sys.platform == "win32":
        installed = Path("C:/Program Files/Tailscale/tailscale.exe")
        if installed.is_file():
            return str(installed)
    return shutil.which("tailscale")


def is_assigned(address):
    """Only an address of this computer can be bound."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        try:
            probe.bind((str(address), 0))
        except OSError:
            return False
    return True


def tailnet_address():
    cli = find_cli()
    if cli is None:
        raise TailnetUnavailable("Tailscale bu bilgisayarda kurulu değil.")
    try:
        done = subprocess.run(
            [cli, "status", "--json", "--peers=false"], capture_output=True, text=True, encoding="utf-8",
            timeout=10, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        status = json.loads(done.stdout)
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        raise TailnetUnavailable("Tailscale hizmetinden yanıt alınamadı.") from error
    state = status.get("BackendState")
    if state != "Running":
        raise TailnetUnavailable(STATES.get(state, "Tailscale bağlantısı hazır değil."))
    for text in (status.get("Self") or {}).get("TailscaleIPs") or ():
        address = ipaddress.ip_address(text)
        if address.version == 4 and address in NETWORK and is_assigned(address):
            return address
    raise TailnetUnavailable("Tailscale çalışıyor, ancak bu bilgisayarın Tailscale IPv4 adresi hazır değil.")
