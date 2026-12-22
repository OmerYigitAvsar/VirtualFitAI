from io import BytesIO

import cv2
import numpy as np
import pytest
from fashn_human_parser.labels import LABELS_TO_IDS
from fastapi.testclient import TestClient
from PIL import Image

from AI import flux_engine, flux_worker
from Backend import jobs, main
from Backend.main import app
from Backend.tests.test_api import photo, wait_for


def submit(client, **fields):
    return client.post("/try-on", data={"category": "tops", **fields}, files={
        "person": ("person.jpg", photo(), "image/jpeg"), "garment": ("garment.jpg", photo(), "image/jpeg"),
    })


@pytest.fixture
def engines(monkeypatch):
    log = []

    class Fake:
        alive = True

        def __init__(self):
            log.append(f"load {self.name}")

        def info(self):
            return {"device": "GPU", "device_name": self.name}

        def close(self):
            log.append(f"close {self.name}")

        def generate_checked(self, *_args):
            log.append(f"run {self.name}")
            type(self).seen = _args
            return photo(), photo(), 4

    fashn, flux = type("Fashn", (Fake,), {"name": "fashn"}), type("Flux", (Fake,), {"name": "flux"})
    monkeypatch.setattr(jobs, "missing_weights", lambda: [])
    monkeypatch.setattr(jobs, "missing_flux", lambda: [])
    monkeypatch.setattr(main, "prepare_job", lambda person, garment: (person, garment, None))
    monkeypatch.setattr(jobs, "Engine", fashn)
    monkeypatch.setattr(jobs, "FluxEngine", flux)
    return log, flux


def finish(client, **fields):
    job = submit(client, **fields)
    assert job.status_code == 202, job.text
    return wait_for(client, job.json()["job_id"], "completed")


def test_only_one_model_is_loaded_and_old_clients_keep_fashn(engines):
    log, _ = engines
    with TestClient(app) as client:
        assert finish(client)["model"] == "fashn"
        assert finish(client, model="flux")["model"] == "flux"
        assert finish(client, model="flux")["model"] == "flux"
        assert client.get("/system-info").json()["model"] == flux_engine.FLUX_NAME
        assert client.get("/system-info?model=flux").json()["model_status"] == "ready"
        other = client.get("/system-info?model=fashn").json()
        assert (other["model"], other["model_status"], other["device"]) == ("FASHN VTON v1.5", "unloaded", "Henüz yüklenmedi")
        finish(client, model="fashn")
    assert log == ["load fashn", "run fashn", "load flux", "run flux", "run flux", "close flux", "load fashn", "run fashn"]


def test_a_dead_flux_process_is_started_again_and_closed_with_the_server(engines, monkeypatch):
    log, flux = engines
    with TestClient(app) as client:
        finish(client, model="flux")
        monkeypatch.setattr(flux, "alive", False)
        finish(client, model="flux")
    assert log == ["load flux", "run flux", "close flux", "load flux", "run flux", "close flux"]


def test_missing_or_unknown_model_is_rejected(engines, monkeypatch):
    monkeypatch.setattr(jobs, "missing_flux", lambda: ["model"])
    with TestClient(app) as client:
        response = submit(client, model="flux")
        assert response.status_code == 503 and "kurulu değil" in response.json()["detail"]
        assert client.get("/system-info?model=flux").json()["model_status"] == "missing"
        assert submit(client, model="other").status_code == 422
        assert submit(client).status_code == 202


def test_garment_type_reaches_flux_only(engines):
    _, flux = engines
    with TestClient(app) as client:
        finish(client, model="flux", category="bottoms", garment_type="trousers")
        assert flux.seen[-1] == "trousers"
        finish(client, garment_type="tshirt")
        assert jobs.Engine.seen[-1] is None and len(jobs.Engine.seen) == 6
        assert submit(client, garment_type="hat").status_code == 422
    assert set(flux_engine.GARMENTS) == set(jobs.GarmentType.__args__)
    assert "full-length" in flux_engine.build_prompt("bottoms", "flat-lay", "trousers")
    assert "shorts" not in flux_engine.build_prompt("bottoms", "flat-lay")


def test_messages_survive_the_pipe():
    stream = BytesIO()
    flux_worker.write(stream, {"prompt": "kıyafet"}, b"one", b"", b"three")
    stream.seek(0)
    assert flux_worker.read(stream) == ({"prompt": "kıyafet"}, [b"one", b"", b"three"])
    assert flux_worker.read(stream) is None


def test_prompt_and_size_for_each_category():
    for category in ("tops", "bottoms", "one-pieces"):
        assert "worn by the person" in flux_engine.build_prompt(category, "model")
        assert "shown in image 2" in flux_engine.build_prompt(category, "flat-lay")
    width, height = flux_engine.fit(Image.new("RGB", (1500, 3100))).size
    assert width % 16 == height % 16 == 0 and width * height <= flux_engine.AREA


def body(offset=0):
    labels = np.zeros((480, 360), np.uint8)
    for name, top, bottom in (("face", 40, 110), ("top", 120, 260), ("pants", 260, 420)):
        labels[top + offset:bottom + offset, 130 + offset:230 + offset] = LABELS_TO_IDS[name]
    return labels


def scene():
    noise = np.random.default_rng(0).normal(0, 1, (60, 45, 3)).astype(np.float32)
    return (cv2.resize(noise, (360, 480), interpolation=cv2.INTER_CUBIC) * 30 + 128).clip(0, 255).astype(np.uint8)


@pytest.mark.parametrize("category, replaced", [("tops", "top"), ("bottoms", "pants")])
def test_only_the_garment_comes_from_the_model(category, replaced):
    photo_pixels = scene()
    moved = np.roll(photo_pixels, (3, 3), (0, 1))
    output = moved.copy()
    # A slightly redrawn face, as the real model returns it.
    output[43:113, 133:233] = moved[43:113, 133:233] * .7 + 20
    assert np.abs(output[60:100, 150:215].astype(int) - moved[60:100, 150:215]).mean() > 10
    for name in ("top", "pants"):
        area = body(3) == LABELS_TO_IDS[name]
        output[area] = (200, 40, 40) if name == replaced else moved[area] * .7 + 20
    result = np.asarray(flux_engine.keep_original(
        Image.fromarray(photo_pixels), Image.fromarray(output), category, body(), body(3))).astype(int)

    def error(area, expected):
        inner = cv2.erode((area == 1).astype(np.uint8), np.ones((25, 25), np.uint8)) > 0
        return np.abs(result[inner] - expected[inner]).mean()

    labels = body(3)
    assert error((labels == LABELS_TO_IDS["face"]) * 1, moved) < 5
    for name in ("top", "pants"):
        area = (labels == LABELS_TO_IDS[name]) * 1
        assert error(area, output if name == replaced else moved) < 5, name


def test_an_unrelated_output_is_not_merged():
    output = Image.fromarray(scene()[::-1, ::-1].copy())
    assert flux_engine.keep_original(Image.fromarray(scene()), output, "tops", body(), body()) is output


def test_a_color_cast_leaves_no_halo_around_the_garment():
    photo_pixels = scene()
    output = np.clip(photo_pixels.astype(int) + (12, 0, -12), 0, 255).astype(np.uint8)
    garment = body() == LABELS_TO_IDS["top"]
    output[garment] = (112, 100, 88)
    result = np.asarray(flux_engine.keep_original(
        Image.fromarray(photo_pixels), Image.fromarray(output), "tops", body(), body())).astype(int)
    background = body() == 0
    assert np.abs(result[background] - photo_pixels[background]).mean() < 2
    assert np.abs(result[garment].mean(axis=0) - 100).max() < 4
