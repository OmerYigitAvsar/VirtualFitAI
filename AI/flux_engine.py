"""FLUX.2 klein 4B try-on through the local ComfyUI installation. ComfyUI itself is only read."""

import logging
import os
import subprocess
from io import BytesIO
from pathlib import Path
from threading import Timer
from time import perf_counter
from types import SimpleNamespace

import cv2
import numpy as np
from PIL import Image

from AI.engine import SEEDS, GenerationRejected, encode_jpeg
from AI.flux_worker import MODEL, TEXT_ENCODER, VAE, read, write

FLUX_NAME = "FLUX.2 klein 4B"
LOG = logging.getLogger(__name__)
STEPS, AREA, TIMEOUT = 4, 1024 * 1024, 420
REPLACED = {
    "tops": ("upper-body garment", "upper-body clothing", "trousers or skirt unchanged, shoes"),
    "bottoms": ("lower-body garment", "lower-body clothing", "top with its print, neckline and length unchanged, shoes"),
    "one-pieces": ("one-piece outfit", "whole outfit including any trousers", "shoes"),
}
# The model guesses badly from a vague word: "trousers, shorts or skirt" turned long jeans into shorts.
GARMENTS = {
    "tshirt": "t-shirt", "shirt": "shirt, buttoned up", "sweater": "knitted sweater", "sweatshirt": "sweatshirt",
    "jacket": "jacket, buttoned or zipped up", "trousers": "full-length long trousers reaching the ankles",
    "skirt": "skirt", "shorts": "shorts", "dress": "dress", "jumpsuit": "one-piece jumpsuit with trouser legs",
}


def comfy_root():
    return Path(os.getenv("VIRTUALFIT_COMFYUI", r"C:\AssetStudio\ComfyUI_windows_portable"))


def missing_flux():
    root = comfy_root()
    models = root / "ComfyUI" / "models"
    files = (root / "python_embeded" / "python.exe", models / "diffusion_models" / MODEL,
             models / "text_encoders" / TEXT_ENCODER, models / "vae" / VAE)
    return [path.name for path in files if not path.is_file()]


def build_prompt(category, photo_type, garment_type=None):
    garment, replaced, kept = REPLACED[category]
    garment = GARMENTS.get(garment_type, garment)
    source = "worn by the person in image 2" if photo_type == "model" else "shown in image 2"
    return (
        f"Dress the person from image 1 in the {garment} {source}, replacing their current {replaced} completely. "
        "Nothing of the old garment stays visible, and its print or logo is gone. "
        "Copy the garment exactly: same colour, pattern, print, length, sleeve length, collar, buttons and pockets. "
        "Do not add accessories, logos or pockets. It fits the body naturally with realistic fabric folds and the lighting of image 1. "
        f"Keep the same face, hair, body shape, pose, hands, {kept}, background and framing. Realistic photo."
    )


def fit(image, area=AREA):
    scale = (area / (image.width * image.height)) ** .5
    size = tuple(max(256, int(edge * scale) // 16 * 16) for edge in image.size)
    return image.convert("RGB").resize(size, Image.Resampling.LANCZOS)


UPPER = ("top", "dress", "scarf", "belt", "arms", "hands", "torso", "jewelry", "bag")
LOWER = ("pants", "skirt", "dress", "belt", "legs")
EDITED = {"tops": UPPER, "bottoms": LOWER, "one-pieces": UPPER + LOWER}


def align(person, output, still):
    """Warp the photo onto the output, using only the parts that the model should not change."""
    size = output.shape[1::-1]
    small = 480 / max(size)
    shape = tuple(round(edge * small) for edge in size)
    before, after = (cv2.resize(cv2.cvtColor(image, cv2.COLOR_RGB2GRAY), shape, interpolation=cv2.INTER_AREA) for image in (person, output))
    mask = cv2.resize(still.astype(np.uint8), shape, interpolation=cv2.INTER_NEAREST)
    matrix = np.eye(2, 3, dtype=np.float32)
    try:
        score, matrix = cv2.findTransformECC(
            after, before, matrix, cv2.MOTION_AFFINE, (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 80, 1e-6), mask, 5)
    except cv2.error:
        return None
    corners = np.array([(0, 0), (shape[0], 0), (0, shape[1]), shape], dtype=np.float32)
    moved = np.abs(corners @ matrix[:, :2].T + matrix[:, 2] - corners).max()
    if score < .9 or moved > max(shape) * .04:
        LOG.info("The original photo was not merged. Match %.2f, shift %.1f px", score, moved)
        return None
    matrix[:, 2] /= small
    return cv2.warpAffine(person, matrix, size, flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE), matrix


def match_light(source, target, still):
    """Undo the slight color cast of the model. Its strength is read around the garment, where both images show the same."""
    size = target.shape[1::-1]
    shape = tuple(edge // 4 for edge in size)
    difference = cv2.resize(source.astype(np.float32) - target, shape, interpolation=cv2.INTER_AREA)
    weight = cv2.resize(still.astype(np.float32), shape, interpolation=cv2.INTER_AREA)
    # Large differences are moved edges, not light.
    weight *= np.abs(difference).max(axis=2) < 40
    sigma = shape[1] * .05
    # The faint wide blur reaches the middle of large garments that the narrow one cannot.
    blurred, total = 0, 1e-6
    for width, share in ((sigma, 1), (sigma * 4, .02)):
        blurred = blurred + share * cv2.GaussianBlur(difference * weight[..., None], (0, 0), width)
        total = total + share * cv2.GaussianBlur(weight, (0, 0), width)
    shift = cv2.resize(blurred / total[..., None], size, interpolation=cv2.INTER_CUBIC)
    return np.clip(target + np.clip(shift, -30, 30), 0, 255)


def keep_original(person, output, category, person_labels, output_labels):
    """Take everything except the garment and nearby skin from the photo, because the model redraws all of it."""
    from fashn_human_parser.labels import LABELS_TO_IDS

    size = output.size
    source = np.asarray(person.convert("RGB").resize(size, Image.Resampling.LANCZOS))
    target = np.asarray(output.convert("RGB"))
    before, after = (cv2.resize(labels.astype(np.uint8), size, interpolation=cv2.INTER_NEAREST) for labels in (person_labels, output_labels))

    def region(labels, *names):
        return np.isin(labels, [LABELS_TO_IDS[name] for name in names])

    def spread(mask, share):
        width = int(size[1] * share) | 1
        return cv2.dilate(mask.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (width, width))) > 0

    edited = EDITED[category]
    still = ~spread(region(before, *edited) | region(after, *edited), .02)
    aligned = align(source, target, still)
    if aligned is None:
        return output
    source, matrix = aligned
    before = cv2.warpAffine(before, matrix, size, flags=cv2.INTER_NEAREST | cv2.WARP_INVERSE_MAP)
    keep = ~spread(region(before, *edited) | region(after, *edited), .012)
    target = match_light(source, target, keep)
    keep |= region(before, "face", "glasses") & region(after, "face", "glasses")
    if category == "bottoms":
        keep |= region(before, "top", "arms", "hands")
    edge = max(3, size[1] * .006)
    # The blend starts at zero on the border, so no outline of the photo can show there.
    alpha = np.clip((cv2.distanceTransform(keep.astype(np.uint8), cv2.DIST_L2, 5) - 1) / edge, 0, 1)[..., None]
    return Image.fromarray((source * alpha + target * (1 - alpha)).round().astype(np.uint8))


class FluxEngine:
    def __init__(self):
        missing = missing_flux()
        if missing:
            raise RuntimeError("FLUX dosyaları eksik: " + ", ".join(missing))
        started = perf_counter()
        self.parser = None
        self.process = subprocess.Popen(
            [str(comfy_root() / "python_embeded" / "python.exe"), "-s", "-B", str(Path(__file__).with_name("flux_worker.py"))],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, cwd=comfy_root(),
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        try:
            self.worker, _ = self._receive()
        except BaseException:
            self.close()
            raise
        self.device = SimpleNamespace(type="cuda" if self.worker["gpu"] else "cpu")
        self.load_seconds = perf_counter() - started

    def _receive(self):
        timer = Timer(TIMEOUT, self.process.kill)
        timer.start()
        try:
            message = read(self.process.stdout)
        finally:
            timer.cancel()
        if message is None:
            raise RuntimeError("FLUX süreci beklenmedik şekilde kapandı.")
        if "error" in message[0]:
            raise RuntimeError(message[0]["error"])
        return message

    @property
    def alive(self):
        return self.process.poll() is None

    def close(self):
        if self.alive:
            self.process.kill()
        self.process.wait()
        self.process.stdin.close()
        self.process.stdout.close()

    def info(self):
        return {
            "device": "GPU" if self.worker["gpu"] else "CPU", "device_name": self.worker["device_name"],
            "torch": self.worker["torch"], "rocm": self.worker["rocm"], "steps": STEPS, "seed": SEEDS[0],
        }

    def render(self, person, garment, category, photo_type, garment_type=None, *, seed=SEEDS[0]):
        images = []
        for image in (fit(person), fit(garment, 768 * 768)):
            with BytesIO() as stream:
                image.save(stream, "PNG", compress_level=1)
                images.append(stream.getvalue())
        width, height = fit(person).size
        write(self.process.stdin, {
            "prompt": build_prompt(category, photo_type, garment_type), "width": width, "height": height, "seed": seed, "steps": STEPS,
        }, *images)
        _, (data,) = self._receive()
        return Image.open(BytesIO(data)).convert("RGB")

    def _parse(self, image):
        if self.parser is None:
            from fashn_human_parser import FashnHumanParser

            from AI.engine import configure_cache
            configure_cache()
            os.environ.setdefault("HF_HUB_OFFLINE", "1")
            self.parser = FashnHumanParser(device="cpu")
        return self.parser.predict(np.asarray(image.convert("RGB")))

    def _finish(self, person, result, category):
        return keep_original(person, result, category, self._parse(fit(person)), self._parse(result))

    def generate_checked(self, person, garment, category, photo_type, pose, diagnostics=None, garment_type=None):
        from AI.diagnostics import save_record
        from AI.pose_quality import output_issue

        for seed in SEEDS:
            started = perf_counter()
            result = self.render(person, garment, category, photo_type, garment_type, seed=seed)
            failure = output_issue(person, result, pose)
            if diagnostics:
                result.save(diagnostics / f"flux-seed-{seed}.png")
                save_record(diagnostics, f"flux-seed-{seed}", {
                    **self.info(), "seed": seed, "category": category, "garment_photo_type": photo_type, "garment_type": garment_type,
                    "seconds": perf_counter() - started, "validation_error": failure,
                })
            if failure is None:
                break
            LOG.info("FLUX attempt with seed %s was not clean: %s", seed, failure)
        else:
            raise GenerationRejected(failure)
        output = encode_jpeg(self._finish(person, result, category))
        comparison = encode_jpeg(person.resize(result.size, Image.Resampling.LANCZOS))
        if diagnostics:
            (diagnostics / "result.jpg").write_bytes(output)
            (diagnostics / "comparison.jpg").write_bytes(comparison)
        return output, comparison, STEPS
