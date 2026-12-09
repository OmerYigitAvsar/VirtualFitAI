import argparse
import json
from io import BytesIO
from pathlib import Path
from threading import Event, Thread
from time import perf_counter

import psutil
from PIL import Image, ImageOps

from AI.engine import Engine


def main():
    parser = argparse.ArgumentParser(description="Gerçek FASHN modelini ölçer.")
    parser.add_argument("--person", type=Path, default=Path("TestImages/model.webp"))
    parser.add_argument("--garment", type=Path, default=Path("TestImages/garment.webp"))
    parser.add_argument("--category", choices=("tops", "bottoms", "one-pieces"), default="tops")
    parser.add_argument("--photo-type", choices=("flat-lay", "model"), default="model")
    parser.add_argument("--name")
    args = parser.parse_args()
    output = Path("TestResults")
    output.mkdir(exist_ok=True)
    name = args.name or args.category
    if Path(name).name != name or name in {"", ".", ".."}:
        parser.error("Geçerli bir dosya adı belirtin.")

    process = psutil.Process()
    peak = [process.memory_info().rss]
    stop = Event()

    def measure_memory():
        while not stop.wait(0.1):
            peak[0] = max(peak[0], process.memory_info().rss)

    monitor = Thread(target=measure_memory, daemon=True)
    monitor.start()
    try:
        engine = Engine()
        gpu = engine.device.type == "cuda"
        if gpu:
            engine.torch.cuda.reset_peak_memory_stats(engine.device)
        with Image.open(args.person) as photo, Image.open(args.garment) as clothing:
            person = ImageOps.exif_transpose(photo).convert("RGB")
            garment = ImageOps.exif_transpose(clothing).convert("RGB")
        start = perf_counter()
        data = engine.generate(person, garment, args.category, args.photo_type)
        seconds = perf_counter() - start
        with Image.open(BytesIO(data)) as image:
            size = image.size
        (output / f"{name}.jpg").write_bytes(data)
        report = {
            **engine.info(), "category": args.category, "photo_type": args.photo_type,
            "person": args.person.name, "garment": args.garment.name,
            "load_seconds": round(engine.load_seconds, 2), "inference_seconds": round(seconds, 2),
            "peak_ram_mib": round(peak[0] / 1024**2),
            "peak_vram_mib": round(engine.torch.cuda.max_memory_allocated(engine.device) / 1024**2) if gpu else None,
            "resolution": size,
        }
        encoded = json.dumps(report, indent=2, ensure_ascii=False)
        (output / f"{name}.json").write_text(encoded + "\n", encoding="utf-8")
        print(encoded)
    finally:
        stop.set()
        monitor.join()


if __name__ == "__main__":
    main()
