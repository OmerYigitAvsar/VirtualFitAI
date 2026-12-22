import asyncio
import gc
import logging
import time
import uuid
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from fastapi import HTTPException
from PIL import Image
from pydantic import BaseModel

from AI.engine import MODEL_NAME, Engine, GenerationRejected, missing_weights
from AI.diagnostics import save_record
from AI.flux_engine import FLUX_NAME, FluxEngine, missing_flux
from AI.pose_quality import Pose

Status = Literal["queued", "running", "completed", "failed", "cancelled"]
Category = Literal["tops", "bottoms", "one-pieces"]
PhotoType = Literal["flat-lay", "model"]
ModelName = Literal["fashn", "flux"]
GarmentType = Literal["tshirt", "shirt", "sweater", "sweatshirt", "jacket", "trousers", "skirt", "dress", "shorts", "jumpsuit"]
MODELS = {"fashn": MODEL_NAME, "flux": FLUX_NAME}
LOG = logging.getLogger(__name__)


def missing_files(model: ModelName):
    # Photo checks and the face mask use the shared files, so FLUX needs only its own.
    return missing_flux() if model == "flux" else missing_weights()


def create_engine(model: ModelName):
    return FluxEngine() if model == "flux" else Engine()


class JobView(BaseModel):
    job_id: str
    status: Status
    elapsed_seconds: int
    message: str
    steps: int | None = None
    model: ModelName = "fashn"


@dataclass(slots=True)
class Job:
    id: str
    created: float
    category: Category
    photo_type: PhotoType
    images: tuple[Image.Image, Image.Image, Pose] | None
    diagnostics: Path | None = None
    status: Status = "queued"
    message: str = "Sırada bekliyor."
    ended: float | None = None
    result: bytes | None = None
    comparison: bytes | None = None
    steps: int | None = None
    model: ModelName = "fashn"
    garment_type: GarmentType | None = None

    def view(self):
        end = time.monotonic() if self.ended is None else self.ended
        return JobView(job_id=self.id, status=self.status, elapsed_seconds=int(end - self.created), message=self.message, steps=self.steps, model=self.model)

    def finish(self, status: Status, message: str):
        self.status = status
        self.message = message
        self.images = None
        self.ended = time.monotonic()


class JobQueue:
    def __init__(self):
        self.jobs: dict[str, Job] = {}
        self.pending: deque[Job] = deque()
        self.signal = asyncio.Event()
        self.engine: Engine | FluxEngine | None = None
        self.engine_model: ModelName | None = None
        self.model_status = "unloaded"
        self.model_info = {}
        self.stopping = False
        self.uploading = 0

    def get(self, job_id: str):
        job = self.jobs.get(job_id)
        if job is None:
            raise HTTPException(404, "İş bulunamadı veya saklama süresi doldu.")
        return job

    def submit(self, images, category: Category, photo_type: PhotoType, job_id=None, diagnostics=None, model: ModelName = "fashn", garment_type: GarmentType | None = None):
        if self.stopping or len(self.pending) >= 3 or len(self.jobs) >= 24:
            raise HTTPException(503, "İşlem sırası dolu. Biraz sonra yeniden deneyin.")
        if missing_files(model):
            raise HTTPException(503, "Model ağırlıkları eksik. Kurulum adımını tamamlayın.")
        job = Job(job_id or uuid.uuid4().hex, time.monotonic(), category, photo_type, images, diagnostics, model=model, garment_type=garment_type)
        self.jobs[job.id] = job
        self.pending.append(job)
        self.signal.set()
        return job

    def cancel(self, job_id: str):
        job = self.get(job_id)
        if job.status == "queued":
            self.pending.remove(job)
        job.result = None
        job.comparison = None
        job.finish("cancelled", "İş iptal edildi ve varsa sonucu silindi.")
        return job

    def status(self, model: ModelName):
        if missing_files(model):
            return "missing"
        return self.model_status if self.engine_model == model else "unloaded"

    def unload(self):
        """Free the GPU, because both models do not fit into it together."""
        engine, self.engine = self.engine, None
        self.engine_model, self.model_status, self.model_info = None, "unloaded", {}
        if engine is None:
            return
        if isinstance(engine, FluxEngine):
            engine.close()
            return
        torch = getattr(engine, "torch", None)
        del engine
        gc.collect()
        if torch and torch.cuda.is_available():
            torch.cuda.empty_cache()

    async def run(self):
        while not self.stopping:
            if not self.pending:
                self.signal.clear()
                await self.signal.wait()
                continue
            job = self.pending.popleft()
            job.status = "running"
            job.message = "Görsel oluşturuluyor."
            try:
                stale = self.engine_model != job.model or not getattr(self.engine, "alive", True)
                if self.engine is not None and stale:
                    await asyncio.to_thread(self.unload)
                if self.engine is None:
                    self.engine_model = job.model
                    self.model_status = "loading"
                    job.message = "Yapay zekâ modeli yükleniyor."
                    self.engine = await asyncio.to_thread(create_engine, job.model)
                    self.model_info = self.engine.info()
                    self.model_status = "ready"
                if job.status != "cancelled":
                    job.message = "Görsel oluşturuluyor."
                    person, garment, pose = job.images
                    extra = (job.garment_type,) if job.model == "flux" else ()
                    result, comparison, steps = await asyncio.to_thread(
                        self.engine.generate_checked, person, garment, job.category, job.photo_type, pose, job.diagnostics, *extra
                    )
                    if job.status != "cancelled":
                        job.result = result
                        job.comparison = comparison
                        job.steps = steps
                        job.finish("completed", "Görsel hazır.")
                    del result, comparison
            except Exception as error:
                LOG.exception("%s işi başarısız %s", MODELS[job.model], job.id)
                if job.diagnostics:
                    try:
                        save_record(job.diagnostics, "error", {"type": type(error).__name__, "message": str(error)})
                    except OSError:
                        LOG.warning("Geliştirici kaydı yazılamadı %s", job.id, exc_info=True)
                if self.engine is None:
                    self.model_status = "error"
                if job.status != "cancelled":
                    out_of_memory = isinstance(error, MemoryError) or "out of memory" in str(error).lower()
                    if out_of_memory:
                        message = "Bellek yetersiz. Diğer uygulamaları kapatıp yeniden deneyin."
                        if isinstance(self.engine, FluxEngine):
                            await asyncio.to_thread(self.unload)
                        elif self.engine and self.engine.device.type == "cuda":
                            self.engine.torch.cuda.empty_cache()
                    elif isinstance(error, GenerationRejected):
                        message = "Geçerli bir kıyafet deneme sonucu oluşturulamadı. Lütfen farklı bir fotoğraf veya kıyafet görseliyle tekrar deneyin."
                    elif self.engine is None:
                        message = "Model yüklenemedi. Kurulum ve sunucu günlüğünü kontrol edin."
                    else:
                        message = "Görsel oluşturulamadı. Fotoğrafları değiştirip yeniden deneyin."
                    job.finish("failed", message)
            finally:
                person = garment = pose = None
        await asyncio.to_thread(self.unload)

    async def expire(self):
        while True:
            await asyncio.sleep(15)
            deadline = time.monotonic() - 15 * 60
            for key, job in list(self.jobs.items()):
                if job.ended is not None and job.ended < deadline:
                    del self.jobs[key]

    def stop(self):
        self.stopping = True
        for job in list(self.pending):
            self.cancel(job.id)
        self.signal.set()
