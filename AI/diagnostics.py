"""Opt-in capture for approved local development images."""

import json
import os
from pathlib import Path

from PIL import Image


def create_capture(job_id: str):
    if os.getenv("VIRTUALFIT_TEST_CAPTURE") != "1":
        return None
    folder = Path(__file__).resolve().parents[1] / "TestResults" / "diagnostics" / job_id
    folder.mkdir(parents=True, exist_ok=False)
    return folder


def save_images(folder: Path, images):
    for name, image in images.items():
        if not isinstance(image, Image.Image):
            image = Image.fromarray(image)
        image.save(folder / f"{name}.png")


def save_record(folder: Path, name: str, data):
    (folder / f"{name}.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
