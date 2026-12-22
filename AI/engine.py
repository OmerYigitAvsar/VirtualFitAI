"""Project integration for FASHN VTON v1.5."""

import os
import sys
from io import BytesIO
from pathlib import Path
from time import perf_counter

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent
WEIGHTS = ROOT / "weights"
REQUIRED_WEIGHTS = ("model.safetensors", "dwpose/yolox_l.onnx", "dwpose/dw-ll_ucoco_384.onnx")
MODEL_NAME = "FASHN VTON v1.5"
SEEDS = (42, 1, 2)


def missing_weights():
    return [name for name in REQUIRED_WEIGHTS if not (WEIGHTS / name).is_file()]


def configure_cache():
    os.environ.setdefault("HF_HOME", str(ROOT / "weights" / "hf-cache"))
    os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
    os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
    cache = ROOT.parent / ".cache" / "miopen"
    for variable, directory in (("MIOPEN_USER_DB_PATH", "db"), ("MIOPEN_CUSTOM_CACHE_DIR", "kernels")):
        path = cache / directory
        path.mkdir(parents=True, exist_ok=True)
        os.environ.setdefault(variable, str(path))


def torch_device():
    import torch

    requested = os.getenv("VIRTUALFIT_DEVICE", "auto").lower()
    if requested not in {"auto", "cpu", "rocm"}:
        raise ValueError("Cihaz seçeneği auto, cpu veya rocm olmalıdır.")
    if requested != "cpu" and torch.version.hip and torch.cuda.is_available():
        for index in range(torch.cuda.device_count()):
            properties = torch.cuda.get_device_properties(index)
            if getattr(properties, "gcnArchName", "").split(":")[0] == "gfx1101":
                return torch.device("cuda", index)
    if requested == "rocm":
        raise RuntimeError("ROCm ile erişilebilen gfx1101 AMD GPU bulunamadı.")
    return torch.device("cpu")


class Engine:
    def __init__(self):
        configure_cache()
        os.environ.setdefault("HF_HUB_OFFLINE", "1")
        import torch
        from fashn_human_parser import FashnHumanParser

        source = str(ROOT / "fashn-vton-1.5" / "src")
        if source not in sys.path:
            sys.path.insert(0, source)
        from fashn_vton import TryOnPipeline
        from fashn_vton.dwpose import DWposeDetector

        class RadeonPipeline(TryOnPipeline):
            def _setup_tryon_model(self):
                precision = os.getenv("VIRTUALFIT_PRECISION", "official")
                if precision != "official":
                    if precision not in {"float16", "bfloat16", "float32"}:
                        raise ValueError("Geçersiz model hassasiyeti.")
                    self.inference_dtype = getattr(torch, precision)
                super()._setup_tryon_model()

            def _setup_pose_model(self):
                self.pose_model = DWposeDetector(
                    checkpoints_dir=str(WEIGHTS / "dwpose"), device="cpu"
                )

            def _setup_hp_model(self):
                self.hp_model = FashnHumanParser(device="cpu")

        self.device = torch_device()
        if self.device.type == "cpu":
            torch.set_num_threads(min(int(os.getenv("VIRTUALFIT_CPU_THREADS", "8")), os.cpu_count() or 1))
        else:
            torch.cuda.set_device(self.device)
            if os.getenv("TORCH_ROCM_AOTRITON_ENABLE_EXPERIMENTAL") != "1":
                os.environ.setdefault("VIRTUALFIT_SDPA_QUERIES", "512")
        self.steps = int(os.getenv("VIRTUALFIT_STEPS", "30"))
        if not 1 <= self.steps <= 50:
            raise ValueError("Örnekleme adımı 1 ile 50 arasında olmalıdır.")
        self.retry_steps = int(os.getenv("VIRTUALFIT_RETRY_STEPS", "0"))
        if self.retry_steps not in (0, 30, 50):
            raise ValueError("Yeniden üretim adımı 0, 30 veya 50 olmalıdır.")
        start = perf_counter()
        self.pipeline = RadeonPipeline(weights_dir=str(WEIGHTS), device=str(self.device))
        self.load_seconds = perf_counter() - start
        self.torch = torch

    def info(self):
        gpu = self.device.type == "cuda"
        return {
            "device": "GPU" if gpu else "CPU",
            "device_name": self.torch.cuda.get_device_name(self.device) if gpu else "CPU",
            "torch": self.torch.__version__,
            "rocm": self.torch.version.hip,
            "dtype": str(self.pipeline.inference_dtype),
            "steps": self.steps,
            "canvas_size": self.pipeline.tryon_model.input_shape[::-1],
            "seed": SEEDS[0],
            "guidance_scale": 1.5,
            "segmentation_free": True,
            "dress_masking": True,
            "retry_steps": self.retry_steps,
        }

    def render(self, person: Image.Image, garment: Image.Image, category: str, photo_type: str, steps=None, *, seed=SEEDS[0], segmentation_free=True):
        if self.device.type == "cuda":
            self.torch.cuda.set_device(self.device)
        result = self.pipeline(
            person, garment, category=category, garment_photo_type=photo_type,
            num_samples=1, num_timesteps=self.steps if steps is None else steps, seed=seed,
            guidance_scale=1.5, segmentation_free=segmentation_free,
        )
        return result.images[0].convert("RGB")

    def generate(self, person: Image.Image, garment: Image.Image, category: str, photo_type: str):
        return encode_jpeg(self.render(person, garment, category, photo_type))

    def _parse_clothing(self, image):
        resized = self.pipeline.pre_resize(image, allow_upsampling=False)
        return self.pipeline.hp_model.predict(np.asarray(resized))

    def generate_checked(self, person, garment, category, photo_type, pose, diagnostics=None):
        from AI.diagnostics import save_images, save_record
        from AI.pose_quality import SPOT_LIMIT, add_ankle_hint, color_spot, dress_output_issue, is_dress_without_pants, output_issue

        masked_dress = category == "one-pieces" and is_dress_without_pants(self._parse_clothing(garment))
        if masked_dress:
            self.pipeline.logger.info("Dress reference detected. Masking the source outfit.")

        garment_labels = self._parse_clothing(garment) if category == "tops" else None
        # Repeating a seed reproduces its defects, so every retry starts from different noise.
        attempts = [(self.steps, SEEDS[0])]
        if self.retry_steps:
            attempts += [(self.retry_steps, seed) for seed in SEEDS[1:]]
        best = None
        for steps, seed in attempts:
            attempt = diagnostics / f"steps-{steps}-seed-{seed}" if diagnostics else None
            started = perf_counter()
            spot = 0.0
            if attempt:
                attempt.mkdir()
                self.pipeline.trace_images = lambda images: save_images(attempt, images)
            self.pipeline.refine_person = add_ankle_hint if masked_dress else None
            try:
                result = self.render(person, garment, category, photo_type, steps=steps, seed=seed, segmentation_free=not masked_dress)
                failure = output_issue(person, result, pose)
                if failure is None and masked_dress:
                    failure = dress_output_issue(self._parse_clothing(result))
                if failure is None and garment_labels is not None:
                    spot = color_spot(person, garment, garment_labels, result, self._parse_clothing(result))
                if attempt:
                    result.save(attempt / "raw-result.png")
            except FloatingPointError as error:
                failure = str(error)
            finally:
                self.pipeline.refine_person = None
                if attempt:
                    self.pipeline.trace_images = None
            if attempt:
                save_record(attempt, "inference", {
                    **self.info(), "steps": steps, "seed": seed, "num_samples": 1, "category": category,
                    "garment_photo_type": photo_type, "segmentation_free": not masked_dress,
                    "seconds": perf_counter() - started,
                    "validation_error": failure, "color_spot": round(spot, 4),
                })
            if failure is None and (best is None or spot < best[0]):
                best = spot, result, steps
            if best and best[0] <= SPOT_LIMIT:
                break
            self.pipeline.logger.info("Attempt with seed %s was not clean: %s", seed, failure or f"color spot {spot:.1%}")
        if best is None:
            raise GenerationRejected(failure)
        # A remaining color spot is only a suspicion. The person check above already passed.
        _, result, steps = best
        output = encode_jpeg(result)
        comparison = encode_jpeg(person.resize(result.size, Image.Resampling.LANCZOS))
        if diagnostics:
            (diagnostics / "result.jpg").write_bytes(output)
            (diagnostics / "comparison.jpg").write_bytes(comparison)
        return output, comparison, steps


class GenerationRejected(ValueError):
    pass


def encode_jpeg(image):
    with BytesIO() as stream:
        image.convert("RGB").save(stream, format="JPEG", quality=96, subsampling=0)
        return stream.getvalue()
