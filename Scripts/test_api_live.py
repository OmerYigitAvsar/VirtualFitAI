import argparse
from io import BytesIO
from pathlib import Path
from time import monotonic, sleep

import httpx
from PIL import Image


def run(client, base, garment, person, name, category, photo_type):
    with person.open("rb") as person_file, garment.open("rb") as garment_file:
        mime = lambda path: "image/webp" if path.suffix == ".webp" else "image/jpeg"
        response = client.post(base + "/try-on", files={
            "person": (person.name, person_file, mime(person)),
            "garment": (garment.name, garment_file, mime(garment)),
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
                Path(f"TestResults/{name}.jpg").write_bytes(image.content)
                print(f"{name} {size[0]}×{size[1]}, {state['elapsed_seconds']} saniye", flush=True)
                break
            assert state["status"] not in {"failed", "cancelled"}, state
            sleep(1.5)
        else:
            raise TimeoutError("Gerçek API sonucu alınamadı.")
    finally:
        assert client.delete(base + f"/jobs/{job}").json()["status"] == "cancelled"
    assert client.get(base + f"/results/{job}").status_code == 409


def main():
    parser = argparse.ArgumentParser(description="Çalışan sunucuda iki gerçek FASHN işi oluşturur.")
    parser.add_argument("--address", default="http://127.0.0.1:8000")
    parser.add_argument("--code")
    parser.add_argument("--prefix", default="api")
    args = parser.parse_args()
    if Path(args.prefix).name != args.prefix or args.prefix in {"", ".", ".."}:
        parser.error("Geçerli bir dosya adı öneki belirtin.")
    official = Path("AI/fashn-vton-1.5/examples/data")
    catalog = Path("MobileApp/Assets/Resources/Catalog")
    Path("TestResults").mkdir(exist_ok=True)
    headers = {"Authorization": f"Bearer {args.code}"} if args.code else {}
    with httpx.Client(timeout=15, headers=headers) as client:
        assert client.get(args.address + "/health").raise_for_status().json()["status"] == "ok"
        run(client, args.address, official / "garment.webp", official / "model.webp", f"{args.prefix}-tops", "tops", "model")
        info = client.get(args.address + "/system-info").raise_for_status().json()
        assert info["model_status"] == "ready"
        print(f"Gerçek model hazır · {info['device']} · {info['torch']}", flush=True)
        run(client, args.address, catalog / "oxford.jpg", official / "garment.webp", f"{args.prefix}-tops-alternate", "tops", "flat-lay")


if __name__ == "__main__":
    main()
