"""Focused tests for deepseek-ocr JSON failures (502 invalid JSON)."""

import pytest

from app.services import ai_client
from app.services.ai_client import AIResponseError, extract_json, generate_json


def test_extract_json_plain_object():
    assert extract_json('{"nik": "123"}') == {"nik": "123"}


def test_extract_json_code_fence_with_trailing_text():
    raw = '```json\n{"nik": "123"}\n```\nHere is the result.'
    assert extract_json(raw) == {"nik": "123"}


def test_extract_json_think_tags_and_preamble():
    raw = "<think>reading the card</think>\nResult: {\"nik\": \"123\"}"
    assert extract_json(raw) == {"nik": "123"}


def test_extract_json_prose_without_json_fails_with_preview():
    with pytest.raises(AIResponseError, match="Model did not return valid JSON"):
        extract_json("The image shows an ID card, number 123.")


def test_extract_json_truncated_ktp_salvages_complete_fields():
    raw = (
        '{"nik": "3404080111110002", '
        '"nama_kepegawaian": "ERI KURNIAWAN, ST TEGALSARI, DAWUKAN", '
        '"alamat": "TEGALSARI, DAWUKAN", '
        '"rt/rw": "006/005", '
        '"kelurahan": "SENDANGTIRTO", '
        '"kecamatan": "KECAMATAN'
    )
    parsed = extract_json(raw)
    assert parsed["nik"] == "3404080111110002"
    assert parsed["rt/rw"] == "006/005"
    assert parsed["kelurahan"] == "SENDANGTIRTO"
    assert parsed["kecamatan"] == "KECAMATAN"


def test_extract_json_truncated_mid_key_drops_incomplete_tail():
    parsed = extract_json('{"a": 1, "b":')
    assert parsed == {"a": 1}


def test_extract_json_garbage_with_brace_still_fails():
    with pytest.raises(AIResponseError, match="Model did not return valid JSON"):
        extract_json("not json {oops")


@pytest.mark.asyncio
async def test_generate_json_salvages_truncation_without_repair_call(
    monkeypatch,
):
    calls = []

    async def fake_generate(prompt, **kwargs):
        calls.append(prompt)
        return {
            "text": '{"nik": "3404080111110002", "kecamatan": "KECAMATAN',
            "tokens_used": 10,
            "model": "deepseek-ocr:latest",
            "done_reason": "length",
        }

    monkeypatch.setattr(ai_client, "generate", fake_generate)
    result = await generate_json("Extract nik.", images_base64=["img"])
    assert result["parsed"]["nik"] == "3404080111110002"
    assert len(calls) == 1


@pytest.mark.asyncio
async def test_generate_json_repairs_prose_via_text_retry(monkeypatch):
    calls = []

    async def fake_generate(prompt, **kwargs):
        calls.append((prompt, kwargs))
        if len(calls) == 1:
            # First call: vision output as prose (deepseek-ocr style).
            assert kwargs.get("images_base64") == ["img"]
            return {
                "text": "The card number is 123.",
                "tokens_used": 10,
                "model": "deepseek-ocr:latest",
                "done_reason": "stop",
            }
        # Repair call must drop images and stay in JSON mode.
        assert kwargs.get("images_base64") in (None, [], {})
        assert kwargs.get("json_mode") is True
        return {
            "text": '{"nik": "123"}',
            "tokens_used": 5,
            "model": "deepseek-ocr:latest",
            "done_reason": "stop",
        }

    monkeypatch.setattr(ai_client, "generate", fake_generate)
    result = await generate_json("Extract nik.", images_base64=["img"])
    assert result["parsed"] == {"nik": "123"}
    assert result["tokens_used"] == 15


@pytest.mark.asyncio
async def test_generate_json_raises_first_error_when_unrepairable(monkeypatch):
    async def fake_generate(prompt, **kwargs):
        return {
            "text": "no json here",
            "tokens_used": 1,
            "model": "deepseek-ocr:latest",
            "done_reason": "length",
        }

    monkeypatch.setattr(ai_client, "generate", fake_generate)
    with pytest.raises(AIResponseError, match="Model did not return valid JSON"):
        await generate_json("Extract nik.", images_base64=["img"])
