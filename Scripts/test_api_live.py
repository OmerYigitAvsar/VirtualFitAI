import argparse
import os
from io import BytesIO
from pathlib import Path
from time import monotonic, sleep

import httpx
from PIL import Image


MIME = {".webp": "image/webp", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}


def run(client, base, garment, person, name, category, photo_type):
    with person.open("rb") as person_file, garment.open("rb") as garment_file:
        response = client.post(base + "/try-on", files={
            "person": (person.name, person_file, MIME[person.suffix.lower()]),
            "garment": (garment.name, garment_file, MIME[garment.suffix.lower()]),
        }, data={"category": category, "photo_type": photo_type})
    assert response.status_code == 202, response.text
    job = response.json()["job_id"]
    assert response.json()["status"] == "queued"
    deadline = monotonic() + 1800
    try:
        while monotonic() < deadline:
            state = client.get(base + f"/jobs/{job}").raise_for_status().json()
            if state["status"] == "completed":
                image = client.get(base + f"/results/{job}").raise_for_status()
                assert image.headers["content-type"] == "image/jpeg"
                assert image.headers["cache-control"] == "no-store"
                with Image.open(BytesIO(image.content)) as decoded:
                    decoded.load()
                    size = decoded.size
                comparison = client.get(base + f"/results/{job}/comparison").raise_for_status()
                with Image.open(BytesIO(comparison.content)) as original:
                    original.load()
                    assert original.size == size
                assert image.content != comparison.content
                Path(f"TestResults/{name}.jpg").write_bytes(image.content)
                Path(f"TestResults/{name}-comparison.jpg").write_bytes(comparison.content)
                print(f"{name} | {job} | {size[0]}×{size[1]} | {state['steps']} adım | {state['elapsed_seconds']} sn", flush=True)
                break
            assert state["status"] not in {"failed", "cancelled"}, state
            sleep(1.5)
        else:
            raise TimeoutError("Gerçek API sonucu alınamadı.")
    finally:
        assert client.delete(base + f"/jobs/{job}").json()["status"] == "cancelled"
    assert client.get(base + f"/results/{job}").status_code == 409
    assert client.get(base + f"/results/{job}/comparison").status_code == 409


def main():
    parser = argparse.ArgumentParser(description="Çalışan sunucuda gerçek FASHN sonuçlarını doğrular.")
    parser.add_argument("--address", default="http://127.0.0.1:8000")
    parser.add_argument("--code", default=os.getenv("VIRTUALFIT_TOKEN"))
    parser.add_argument("--prefix", default="api")
    parser.add_argument("--person", type=Path, default=Path("TestImages/pose-standing.png"))
    parser.add_argument("--case", action="append", choices=("shirt", "hoodie", "denim", "dress", "model"))
    args = parser.parse_args()
    if Path(args.prefix).name != args.prefix or args.prefix in {"", ".", ".."}:
        parser.error("Geçerli bir dosya adı öneki belirtin.")
    if not args.person.is_file() or args.person.suffix.lower() not in MIME:
        parser.error("--person ile doğrulama için izinli bir boydan JPEG, PNG veya WebP fotoğrafı belirtin.")
    official = Path("AI/fashn-vton-1.5/examples/data")
    catalog = Path("MobileApp/Assets/Resources/Catalog")
    cases = {
        "shirt": (catalog / "shirt.jpg", "tops", "flat-lay"),
        "hoodie": (catalog / "hoodie.jpg", "tops", "flat-lay"),
        "denim": (catalog / "denim.jpg", "bottoms", "flat-lay"),
        "dress": (catalog / "dress.jpg", "one-pieces", "flat-lay"),
        "model": (official / "garment.webp", "tops", "model"),
    }
    Path("TestResults").mkdir(exist_ok=True)
    headers = {"Authorization": f"Bearer {args.code}"} if args.code else {}
    with httpx.Client(timeout=40, headers=headers) as client:
        assert client.get(args.address + "/health").raise_for_status().json()["status"] == "ok"
        for name in args.case or cases:
            garment, category, photo_type = cases[name]
            run(client, args.address, garment, args.person, f"{args.prefix}-{name}", category, photo_type)
        info = client.get(args.address + "/system-info").raise_for_status().json()
        assert info["model_status"] == "ready"
        print(f"Gerçek model hazır · {info['device']} · {info['torch']}", flush=True)


if __name__ == "__main__":
    main()
