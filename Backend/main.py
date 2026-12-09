import asyncio
import os
import secrets
from contextlib import asynccontextmanager, suppress
from typing import Annotated

from fastapi import FastAPI, File, Form, HTTPException, Request, Response, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import Headers

from AI.engine import MODEL_NAME, missing_weights
from Backend.images import MAX_BODY, decode_image, read_upload
from Backend.jobs import Category, JobQueue, JobView, PhotoType

PRIVATE = {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"}


class RequestLimits:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        headers = Headers(scope=scope)
        token = os.getenv("VIRTUALFIT_TOKEN", "")
        if token and not secrets.compare_digest(headers.get("authorization", "").encode(), f"Bearer {token}".encode()):
            return await JSONResponse({"detail": "Yerel sunucu erişim kodunu kontrol edin."}, 401, headers=PRIVATE)(scope, receive, send)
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


app = FastAPI(title="VirtualFit AI", version="1.0.0", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(RequestLimits)


@app.exception_handler(RequestValidationError)
async def validation_error(_request, _error):
    return JSONResponse({"detail": "İki fotoğraf, desteklenen kategori ve geçerli kıyafet fotoğraf türü gönderin."}, 422, headers=PRIVATE)


@app.get("/health")
def health(request: Request, response: Response):
    response.headers.update(PRIVATE)
    return {"status": "ok", "model_status": "missing" if missing_weights() else request.app.state.jobs.model_status}


@app.get("/system-info")
def system_info(request: Request, response: Response):
    response.headers.update(PRIVATE)
    service = request.app.state.jobs
    return {
        "model": MODEL_NAME,
        "version": app.version,
        "device": "Belirleniyor" if service.model_status == "loading" else "Henüz yüklenmedi",
        "model_status": "missing" if missing_weights() else service.model_status,
        **service.model_info,
    }


@app.post("/try-on", status_code=202, response_model=JobView)
async def try_on(
    request: Request, response: Response,
    person: Annotated[UploadFile, File()], garment: Annotated[UploadFile, File()],
    category: Annotated[Category, Form()], photo_type: Annotated[PhotoType, Form()] = "flat-lay",
):
    response.headers.update(PRIVATE)
    try:
        images = []
        for upload, label in ((person, "Kişi fotoğrafı"), (garment, "Kıyafet görseli")):
            payload = await read_upload(upload, label)
            images.append(await run_in_threadpool(decode_image, payload, upload.content_type, label))
    finally:
        await person.close()
        await garment.close()
    return request.app.state.jobs.submit(tuple(images), category, photo_type).view()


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


@app.delete("/jobs/{job_id}", response_model=JobView)
async def delete_job(job_id: str, request: Request, response: Response):
    response.headers.update(PRIVATE)
    return request.app.state.jobs.cancel(job_id).view()
