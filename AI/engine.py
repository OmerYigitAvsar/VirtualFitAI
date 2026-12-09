"""Project integration for the unmodified FASHN VTON source tree."""

import os
import sys
from io import BytesIO
from pathlib import Path
from time import perf_counter

from PIL import Image

ROOT = Path(__file__).resolve().parent
WEIGHTS = ROOT / "weights"
REQUIRED_WEIGHTS = ("model.safetensors", "dwpose/yolox_l.onnx", "dwpose/dw-ll_ucoco_384.onnx")
MODEL_NAME = "FASHN VTON v1.5"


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
                if self.device.type == "cpu" and os.getenv("VIRTUALFIT_CPU_BF16") == "1":
                    self.inference_dtype = torch.bfloat16
                if self.device.type == "cuda" and os.getenv("VIRTUALFIT_GPU_FP16") == "1":
                    self.inference_dtype = torch.float16
                super()._setup_tryon_model()
                compact = "VIRTUALFIT_CPU_COMPACT" if self.device.type == "cpu" else "VIRTUALFIT_GPU_COMPACT"
                if os.getenv(compact) == "1":
                    self.tryon_model.input_shape = (432, 288)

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
        self.steps = int(os.getenv("VIRTUALFIT_STEPS", "20"))
        if not 1 <= self.steps <= 50:
            raise ValueError("Örnekleme adımı 1 ile 50 arasında olmalıdır.")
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
        }

    def generate(self, person: Image.Image, garment: Image.Image, category: str, photo_type: str):
        result = self.pipeline(
            person, garment, category=category, garment_photo_type=photo_type,
            num_samples=1, num_timesteps=self.steps, seed=42,
        )
        with BytesIO() as stream:
            result.images[0].convert("RGB").save(stream, format="JPEG", quality=94)
            return stream.getvalue()
