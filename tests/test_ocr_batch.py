"""Batch endpoint runs files concurrently and keeps file order."""

import asyncio
import io
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from PIL import Image

import app.api.v1.ocr as ocr_module
from app.core.deps import get_current_tenant
from app.main import app


def _png_bytes(color=(255, 255, 255)):
    img = Image.new("RGB", (64, 64), color)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture()
def client_and_stub(monkeypatch):
    app.dependency_overrides[get_current_tenant] = lambda: SimpleNamespace(id=1)

    state = {"current": 0, "peak": 0}

    async def fake_perform_ocr(**kwargs):
        state["current"] += 1
        state["peak"] = max(state["peak"], state["current"])
        try:
            await asyncio.sleep(0.05)
        finally:
            state["current"] -= 1
        images = kwargs.get("images_base64") or []
        return {
            "data": {"n_images": len(images)},
            "model": "stub",
            "tokens_used": 1,
        }

    monkeypatch.setattr(ocr_module, "perform_ocr", fake_perform_ocr)
    with TestClient(app) as client:
        yield client, state
    app.dependency_overrides.pop(get_current_tenant, None)


def test_batch_runs_concurrently_in_file_order(client_and_stub):
    client, state = client_and_stub
    files = [
        ("files", (f"doc{i}.png", _png_bytes(), "image/png")) for i in range(3)
    ]
    response = client.post(
        "/v1/ocr/process-batch",
        data={"request_id": "req_batch_1", "target_fields": "f1"},
        files=files,
    )
    assert response.status_code == 200, response.text
    payload = response.json()
    assert [r["filename"] for r in payload["results"]] == [
        "doc0.png",
        "doc1.png",
        "doc2.png",
    ]
    assert [r["request_id"] for r in payload["results"]] == [
        "req_batch_1-1",
        "req_batch_1-2",
        "req_batch_1-3",
    ]
    assert state["peak"] > 1
