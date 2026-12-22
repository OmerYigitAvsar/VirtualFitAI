from io import BytesIO
from threading import Event
from time import monotonic, sleep

from fastapi.testclient import TestClient
from PIL import Image

from Backend import jobs, main
from Backend.images import MAX_BODY
from Backend.main import app


def photo():
    with BytesIO() as stream:
        Image.new("RGB", (64, 96), "ivory").save(stream, "JPEG")
        return stream.getvalue()


def post(client, category="tops", person=None):
    return client.post("/try-on", data={"category": category}, files={
        "person": person if person else ("person.jpg", photo(), "image/jpeg"),
        "garment": ("garment.jpg", photo(), "image/jpeg"),
    })


def wait_for(client, job_id, expected):
    deadline = monotonic() + 3
    while monotonic() < deadline:
        job = client.get(f"/jobs/{job_id}").json()
        if job["status"] == expected:
            return job
        sleep(.03)
    raise AssertionError(f"{expected} durumu gelmedi: {job}")


def test_health_system_and_missing_job():
    with TestClient(app) as client:
        assert client.get("/health").json()["status"] == "ok"
        assert client.get("/system-info").json()["model"] == "FASHN VTON v1.5"
        assert client.get("/jobs/unknown").status_code == 404
        assert client.get("/results/unknown").status_code == 404
        assert client.delete("/jobs/unknown").status_code == 404


def test_file_validation_and_limits():
    with TestClient(app) as client:
        assert post(client, category="unsupported").status_code == 422
        assert post(client, person=("a.jpg", b"text", "text/plain")).status_code == 415
        assert post(client, person=("a.jpg", b"text", "image/jpeg")).status_code == 422
        assert post(client, person=("a.png", photo(), "image/png")).status_code == 415
        assert client.post("/try-on", content=b"", headers={"Content-Length": str(MAX_BODY + 1)}).status_code == 413
        assert client.post("/try-on", content=b"", headers={"Content-Length": "-1"}).status_code == 400
        invalid_pose = post(client)
        assert invalid_pose.status_code == 422
        assert "çözünürlüklü" in invalid_pose.json()["detail"]


def test_access_code(monkeypatch):
    monkeypatch.setenv("VIRTUALFIT_TOKEN", "unit-test-code")
    with TestClient(app) as client:
        assert client.get("/health").status_code == 401
        assert client.get("/health", headers={"Authorization": "Bearer invalid"}).status_code == 401
        assert client.get("/health", headers={"Authorization": "Bearer unit-test-code"}).status_code == 200


def test_queue_saturation_cancellation_and_model_error(monkeypatch):
    started, release = Event(), Event()

    def unavailable_engine():
        started.set()
        release.wait(8)
        raise MemoryError("Test denetiminde bellek hatası")

    monkeypatch.setattr(jobs, "missing_weights", lambda: [])
    monkeypatch.setattr(main, "prepare_job", lambda person, garment: (person, garment, None))
    monkeypatch.setattr(jobs, "Engine", unavailable_engine)
    with TestClient(app) as client:
        try:
            active = post(client).json()["job_id"]
            assert started.wait(3)
            first, second, third = [post(client).json()["job_id"] for _ in range(3)]
            assert post(client).status_code == 503
            assert client.get(f"/results/{active}").status_code == 409
            assert client.delete(f"/jobs/{active}").json()["status"] == "cancelled"
            assert client.delete(f"/jobs/{first}").json()["status"] == "cancelled"
            assert post(client).status_code == 202
        finally:
            release.set()
        assert "Bellek yetersiz" in wait_for(client, second, "failed")["message"]
        assert wait_for(client, third, "failed")
        assert client.get(f"/jobs/{first}").json()["status"] == "cancelled"
        assert client.get("/health").json()["model_status"] == "error"


def test_invalid_generation_never_has_result_or_comparison(monkeypatch):
    class RejectingEngine:
        def info(self):
            return {}

        def generate_checked(self, *_args):
            raise jobs.GenerationRejected("Test sonucu vücut kontrolünden geçmedi")

    monkeypatch.setattr(jobs, "missing_weights", lambda: [])
    monkeypatch.setattr(main, "prepare_job", lambda person, garment: (person, garment, None))
    monkeypatch.setattr(jobs, "Engine", RejectingEngine)
    with TestClient(app) as client:
        created = post(client)
        assert created.status_code == 202
        job_id = created.json()["job_id"]
        assert "Geçerli bir kıyafet" in wait_for(client, job_id, "failed")["message"]
        assert client.get(f"/results/{job_id}").status_code == 409
        assert client.get(f"/results/{job_id}/comparison").status_code == 409
