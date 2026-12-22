"""Keeps the access code of the Tailscale server encrypted for the current Windows user."""
import ctypes
import secrets
import sys
from ctypes import wintypes
from pathlib import Path

PATH = Path(__file__).resolve().parents[1] / ".runtime" / "access-code.bin"


class Blob(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("data", ctypes.POINTER(ctypes.c_char))]


def _dpapi(name, payload):
    if sys.platform != "win32":
        raise RuntimeError("Kalıcı erişim kodu yalnızca Windows'ta saklanır. VIRTUALFIT_TOKEN değişkenini kullanın.")
    source = Blob(len(payload), ctypes.create_string_buffer(payload, len(payload)))
    target = Blob()
    no_prompt = 1
    call = getattr(ctypes.WinDLL("crypt32", use_last_error=True), name)
    if not call(ctypes.byref(source), None, None, None, None, no_prompt, ctypes.byref(target)):
        raise RuntimeError("Kayıtlı erişim kodu bu Windows hesabıyla açılamadı.")
    try:
        return ctypes.string_at(target.data, target.size)
    finally:
        free = ctypes.windll.kernel32.LocalFree
        free.argtypes = [ctypes.c_void_p]
        free(target.data)


def load_or_create(path=PATH):
    if path.is_file():
        return _dpapi("CryptUnprotectData", path.read_bytes()).decode()
    code = secrets.token_urlsafe(18)
    path.parent.mkdir(exist_ok=True)
    staged = path.with_suffix(".part")
    staged.write_bytes(_dpapi("CryptProtectData", code.encode()))
    staged.replace(path)
    return code
