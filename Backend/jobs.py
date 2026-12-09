import asyncio
import logging
import time
import uuid
from collections import deque
from dataclasses import dataclass
from typing import Literal

from fastapi import HTTPException
from PIL import Image
from pydantic import BaseModel

from AI.engine import Engine, missing_weights

Status = Literal["queued", "running", "completed", "failed", "cancelled"]
Category = Literal["tops", "bottoms", "one-pieces"]
PhotoType = Literal["flat-lay", "model"]
LOG = logging.getLogger(__name__)


class JobView(BaseModel):
    job_id: str
    status: Status
    elapsed_seconds: int
    message: str


@dataclass(slots=True)
class Job:
    id: str
    created: float
    category: Category
    photo_type: PhotoType
    images: tuple[Image.Image, Image.Image] | None
    status: Status = "queued"
    message: str = "Sırada bekliyor."
    ended: float | None = None
    result: bytes | None = None

    def view(self):
        end = time.monotonic() if self.ended is None else self.ended
        return JobView(job_id=self.id, status=self.status, elapsed_seconds=int(end - self.created), message=self.message)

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
        self.engine: Engine | None = None
        self.model_status = "unloaded"
        self.model_info = {}
        self.stopping = False
        self.uploading = 0

    def get(self, job_id: str):
        job = self.jobs.get(job_id)
        if job is None:
            raise HTTPException(404, "İş bulunamadı veya saklama süresi doldu.")
        return job

    def submit(self, images, category: Category, photo_type: PhotoType):
        if self.stopping or len(self.pending) >= 3 or len(self.jobs) >= 24:
            raise HTTPException(503, "İşlem sırası dolu. Biraz sonra yeniden deneyin.")
        if missing_weights():
            raise HTTPException(503, "Model ağırlıkları eksik. Kurulum adımını tamamlayın.")
        job = Job(uuid.uuid4().hex, time.monotonic(), category, photo_type, images)
        self.jobs[job.id] = job
        self.pending.append(job)
        self.signal.set()
        return job

    def cancel(self, job_id: str):
        job = self.get(job_id)
        if job.status == "queued":
            self.pending.remove(job)
        job.result = None
        job.finish("cancelled", "İş iptal edildi ve varsa sonucu silindi.")
        return job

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
                if self.engine is None:
                    self.model_status = "loading"
                    job.message = "Yapay zekâ modeli yükleniyor."
                    self.engine = await asyncio.to_thread(Engine)
                    self.model_info = self.engine.info()
                    self.model_status = "ready"
                if job.status != "cancelled":
                    job.message = "Görsel oluşturuluyor."
                    result = await asyncio.to_thread(self.engine.generate, *job.images, job.category, job.photo_type)
                    if job.status != "cancelled":
                        job.result = result
                        job.finish("completed", "Görsel hazır.")
                    del result
            except Exception as error:
                LOG.exception("FASHN işi başarısız %s", job.id)
                if self.engine is None:
                    self.model_status = "error"
                if job.status != "cancelled":
                    out_of_memory = isinstance(error, MemoryError) or "out of memory" in str(error).lower()
                    if out_of_memory:
                        message = "Bellek yetersiz. Diğer uygulamaları kapatıp yeniden deneyin."
                        if self.engine and self.engine.device.type == "cuda":
                            self.engine.torch.cuda.empty_cache()
                    elif self.engine is None:
                        message = "Model yüklenemedi. Kurulum ve sunucu günlüğünü kontrol edin."
                    else:
                        message = "Görsel oluşturulamadı. Fotoğrafları değiştirip yeniden deneyin."
                    job.finish("failed", message)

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
