import asyncio
import json
import socket
import subprocess
import sys
from ipaddress import IPv4Address
from types import SimpleNamespace

import pytest

from Backend import access_code, autostart, server, tailnet


def fake_status(monkeypatch, status, code=0):
    monkeypatch.setattr(tailnet, "find_cli", lambda: "tailscale.exe")
    monkeypatch.setattr(tailnet, "is_assigned", lambda address: True)
    monkeypatch.setattr(tailnet.subprocess, "run", lambda *a, **k: SimpleNamespace(returncode=code, stdout=json.dumps(status), stderr=""))


def running(*addresses):
    return {"BackendState": "Running", "Self": {"TailscaleIPs": list(addresses)}}


def test_tailnet_address_comes_from_tailscale(monkeypatch):
    fake_status(monkeypatch, running("fd7a:115c:a1e0::1", "100.101.2.3"))
    assert tailnet.tailnet_address() == IPv4Address("100.101.2.3")


@pytest.mark.parametrize("status, text", [
    ({"BackendState": "NeedsLogin"}, "giriş"),
    ({"BackendState": "Stopped"}, "kapalı"),
    (running(), "adres"),
    (running("192.168.1.5"), "adres"),
    (running("8.8.8.8"), "adres"),
])
def test_unready_tailnet_has_a_readable_reason(monkeypatch, status, text):
    fake_status(monkeypatch, status)
    with pytest.raises(tailnet.TailnetUnavailable, match=text):
        tailnet.tailnet_address()


def test_tailnet_address_must_belong_to_this_computer(monkeypatch):
    fake_status(monkeypatch, running("100.101.2.3"))
    monkeypatch.setattr(tailnet, "is_assigned", lambda address: False)
    with pytest.raises(tailnet.TailnetUnavailable):
        tailnet.tailnet_address()


def test_missing_tailscale_is_reported(monkeypatch):
    monkeypatch.setattr(tailnet, "find_cli", lambda: None)
    with pytest.raises(tailnet.TailnetUnavailable, match="kurulu"):
        tailnet.tailnet_address()


@pytest.mark.parametrize("host", ["0.0.0.0", "8.8.8.8", "100.101.2.3"])
def test_local_mode_rejects_public_and_tailscale_addresses(monkeypatch, host, capsys):
    monkeypatch.setattr(sys, "argv", ["server", "--host", host])
    with pytest.raises(SystemExit) as error:
        server.main()
    assert error.value.code == 2


def test_tailscale_mode_does_not_accept_a_manual_host(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["server", "--tailscale", "--host", "192.168.1.5"])
    with pytest.raises(SystemExit) as error:
        server.main()
    assert error.value.code == 2


def test_lock_blocks_a_second_owner_and_survives_a_crash(tmp_path):
    path = tmp_path / "server.lock"
    path.write_text("left behind by a crash", encoding="utf-8")
    first = server.acquire(path)
    assert first is not None
    assert len(path.read_text(encoding="utf-8")) == 32
    assert server.acquire(path) is None
    server.release(first, path)
    again = server.acquire(path)
    assert again is not None
    server.release(again, path)
    assert not path.exists()


def test_lock_is_released_when_the_process_dies(tmp_path):
    path = tmp_path / "server.lock"
    script = "import sys,os,pathlib; from Backend.server import acquire; h=acquire(pathlib.Path(sys.argv[1])); os._exit(9 if h else 1)"
    assert subprocess.run([sys.executable, "-c", script, str(path)], cwd=server.RUNTIME.parent).returncode == 9
    assert path.exists()
    handle = server.acquire(path)
    assert handle is not None
    server.release(handle, path)


@pytest.mark.skipif(sys.platform != "win32", reason="DPAPI")
def test_access_code_is_stable_and_encrypted_on_disk(tmp_path):
    path = tmp_path / "code.bin"
    code = access_code.load_or_create(path)
    assert len(code) >= 24
    assert access_code.load_or_create(path) == code
    assert code.encode() not in path.read_bytes()


def supervise(monkeypatch, tmp_path, codes):
    waits, runs = [], []
    monkeypatch.setattr(autostart, "RUNTIME", tmp_path)

    def run_server(port, log):
        runs.append(port)
        return codes[len(runs) - 1]

    monkeypatch.setattr(autostart, "run_server", run_server)
    monkeypatch.setattr(autostart, "pause", lambda seconds, stop: waits.append(seconds) or stop.exists())
    return autostart.supervise(8000), runs, waits


def test_supervisor_retries_after_a_crash_and_ends_after_a_requested_stop(monkeypatch, tmp_path):
    result, runs, waits = supervise(monkeypatch, tmp_path, [1, 3, 0])
    assert result == 0
    assert len(runs) == 3
    assert waits[1] > waits[0]


def test_second_supervisor_leaves_without_starting_a_server(monkeypatch, tmp_path):
    held = server.acquire(tmp_path / "autostart.lock")
    result, runs, _ = supervise(monkeypatch, tmp_path, [0])
    server.release(held, tmp_path / "autostart.lock")
    assert result == 0
    assert runs == []


def test_lost_tailnet_stops_the_server_and_output_never_contains_the_code(monkeypatch, tmp_path, capfd):
    host, answers = IPv4Address("127.0.0.1"), []

    def address():
        answers.append(1)
        if len(answers) > 1:
            raise tailnet.TailnetUnavailable("Tailscale bağlantısı kapalı.")
        return host

    monkeypatch.setattr(server, "tailnet_address", address)
    monkeypatch.setattr(server, "TAILNET_CHECK_SECONDS", .05)
    monkeypatch.setenv("VIRTUALFIT_TOKEN", "do-not-print-me")
    with socket.socket() as probe:
        probe.bind((str(host), 0))
        port = probe.getsockname()[1]
    with pytest.raises(tailnet.TailnetUnavailable, match="kapalı"):
        asyncio.run(server.run(host, port, tmp_path / "s.lock", tmp_path / "s.stop", tailscale=True))
    assert len(answers) == 1 + server.TAILNET_FAILURES
    output = capfd.readouterr()
    assert "do-not-print-me" not in output.out + output.err
