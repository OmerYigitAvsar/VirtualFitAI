import asyncio
import logging
import os
import secrets
from contextlib import asynccontextmanager, suppress
from typing import Annotated
from uuid import uuid4

from fastapi import FastAPI, File, Form, HTTPException, Request, Response, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import Headers

from AI.diagnostics import create_capture, save_images, save_record
from AI.pose_quality import PhotoRejected, prepare_job
from Backend.images import MAX_BODY, decode_image, read_upload
from Backend.jobs import MODELS, Category, GarmentType, JobQueue, JobView, ModelName, PhotoType, missing_files

PRIVATE = {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"}
LOG = logging.getLogger(__name__)


def prepare_uploads(job_id, uploads):
    diagnostics = create_capture(job_id)
    try:
        images = []
        for (data, mime, label), key in zip(uploads, ("person", "garment")):
            if diagnostics:
                (diagnostics / f"received-{key}.{mime.split('/')[-1]}").write_bytes(data)
            images.append(decode_image(data, mime, label))
        if diagnostics:
            save_images(diagnostics, dict(zip(("oriented-person", "oriented-garment"), images)))
        prepared = prepare_job(*images)
        if diagnostics:
            save_images(diagnostics, {"framed-person": prepared[0]})
        return prepared, diagnostics
    except Exception as error:
        if diagnostics:
            save_record(diagnostics, "error", {"type": type(error).__name__, "message": str(error)})
        raise


class RequestLimits:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        headers = Headers(scope=scope)
        token = os.getenv("VIRTUALFIT_TOKEN", "")
        if token and not secrets.compare_digest(headers.get("authorization", "").encode(), f"Bearer {token}".encode()):
            return await JSONResponse({"detail": "Sunucu erişim kodunu kontrol edin."}, 401, headers=PRIVATE)(scope, receive, send)
        if scope["method"] != "POST" or scope["path"] != "/try-on":
            return await self.app(scope, receive, send)
        length = headers.get("content-length")
        if length is not None and (not length.isascii() or not length.isdecimal() or len(length) > 12):
            return await JSONResponse({"detail": "İstek uzunluğu geçersiz."}, 400, headers=PRIVATE)(scope, receive, send)
        if length is not None and int(length) > MAX_BODY:
            return await JSONResponse({"detail": "İstek boyutu sınırı aşıldı."}, 413, headers=PRIVATE)(scope, receive, send)

        service = scope["app"].state.jobs
        if service.uploading >= 2:
            return await JSONResponse({"detail": "Sunucu yeni görsel alımıyla meşgul."}, 503, headers=PRIVATE)(scope, receive, send)
        seen = 0

        async def bounded_receive():
            nonlocal seen
            event = await receive()
            seen += len(event.get("body", b""))
            if seen > MAX_BODY:
                raise HTTPException(413, "İstek boyutu sınırı aşıldı.")
            return event

        service.uploading += 1
        try:
            await self.app(scope, bounded_receive, send)
        finally:
            service.uploading -= 1


@asynccontextmanager
async def lifespan(app: FastAPI):
    service = app.state.jobs = JobQueue()
    worker = asyncio.create_task(service.run())
    expiry = asyncio.create_task(service.expire())
    try:
        yield
    finally:
        service.stop()
        expiry.cancel()
        with suppress(asyncio.CancelledError):
            await expiry
        await worker


app = FastAPI(title="VirtualFit AI", version="1.3.0", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(RequestLimits)


@app.exception_handler(RequestValidationError)
async def validation_error(_request, _error):
    return JSONResponse({"detail": "İki fotoğraf, desteklenen kategori, geçerli kıyafet fotoğraf türü ve model gönderin."}, 422, headers=PRIVATE)


@app.get("/health")
def health(request: Request, response: Response):
    response.headers.update(PRIVATE)
    service = request.app.state.jobs
    return {"status": "ok", "model_status": service.status(service.engine_model or "fashn")}


@app.get("/system-info")
def system_info(request: Request, response: Response, model: ModelName | None = None):
    response.headers.update(PRIVATE)
    service = request.app.state.jobs
    model = model or service.engine_model or "fashn"
    status = service.status(model)
    return {
        "model": MODELS[model],
        "version": app.version,
        "device": "Belirleniyor" if status == "loading" else "Henüz yüklenmedi",
        "model_status": status,
        "models": {name: "missing" if missing_files(name) else "available" for name in MODELS},
        **(service.model_info if service.engine_model == model else {}),
    }


@app.post("/try-on", status_code=202, response_model=JobView)
async def try_on(
    request: Request, response: Response,
    person: Annotated[UploadFile, File()], garment: Annotated[UploadFile, File()],
    category: Annotated[Category, Form()], photo_type: Annotated[PhotoType, Form()] = "flat-lay",
    model: Annotated[ModelName, Form()] = "fashn",
    garment_type: Annotated[GarmentType | None, Form()] = None,
):
    response.headers.update(PRIVATE)
    if model == "flux" and missing_files(model):
        raise HTTPException(503, "Seçilen yapay zekâ modeli bu bilgisayarda kurulu değil. Ayarlar ekranından diğer modeli seçin.")
    job_id = uuid4().hex
    try:
        uploads = []
        for upload, label in ((person, "Kişi fotoğrafı"), (garment, "Kıyafet görseli")):
            payload = await read_upload(upload, label)
            uploads.append((payload, upload.content_type, label))
    finally:
        await person.close()
        await garment.close()
    try:
        prepared, diagnostics = await run_in_threadpool(prepare_uploads, job_id, uploads)
    except PhotoRejected as error:
        raise HTTPException(422, str(error)) from error
    except (ImportError, OSError, RuntimeError) as error:
        LOG.exception("Fotoğraf doğrulaması başarısız %s", job_id)
        raise HTTPException(503, "Fotoğraf doğrulaması başlatılamadı. Sunucu kurulumunu kontrol edin.") from error
    return request.app.state.jobs.submit(prepared, category, photo_type, job_id, diagnostics, model, garment_type).view()


@app.get("/jobs/{job_id}", response_model=JobView)
async def job_status(job_id: str, request: Request, response: Response):
    response.headers.update(PRIVATE)
    return request.app.state.jobs.get(job_id).view()


@app.get("/results/{job_id}")
async def job_result(job_id: str, request: Request):
    job = request.app.state.jobs.get(job_id)
    if job.result is None:
        raise HTTPException(409, "Bu işin indirilebilir bir sonucu yok.")
    return Response(job.result, media_type="image/jpeg", headers=PRIVATE)


@app.get("/results/{job_id}/comparison")
async def comparison_image(job_id: str, request: Request):
    job = request.app.state.jobs.get(job_id)
    if job.comparison is None:
        raise HTTPException(409, "Bu işin indirilebilir bir kişi kadrajı yok.")
    return Response(job.comparison, media_type="image/jpeg", headers=PRIVATE)


@app.delete("/jobs/{job_id}", response_model=JobView)
async def delete_job(job_id: str, request: Request, response: Response):
    response.headers.update(PRIVATE)
    return request.app.state.jobs.cancel(job_id).view()
