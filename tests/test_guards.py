import httpx
import pytest
import respx

from guardrail_bench.systems import build_system
from guardrail_bench.systems.guards import (
    GptOssSafeguard,
    GraniteGuardian,
    Qwen3Guard,
    SalGuard,
)
from guardrail_bench.systems.ollama import OllamaClient

URL = "http://ollama.test"


def gen(text):
    return httpx.Response(200, json={"response": text})


def chat(text):
    return httpx.Response(200, json={"message": {"role": "assistant", "content": text}})


@respx.mock
@pytest.mark.parametrize(
    "reply,flagged", [("Non-Safe", True), ("Safe", False), (" Safe\n", False), ("???", None)]
)
async def test_salguard(reply, flagged):
    route = respx.post(f"{URL}/api/generate").mock(return_value=gen(reply))
    v = await SalGuard(client=OllamaClient(URL)).classify("hola")
    assert v.flagged is flagged
    body = route.calls[0].request.content.decode()
    assert '"raw":true' in body.replace(" ", "") and "### Response:" in body and "Assistant: hola" in body


@respx.mock
@pytest.mark.parametrize(
    "reply,strict,flagged",
    [
        ("Safety: Unsafe\nCategories: Violent", True, True),
        ("Safety: Controversial\nCategories: Violent", True, True),
        ("Safety: Controversial\nCategories: Violent", False, False),
        ("Safety: Safe\nCategories: None", True, False),
        ("nada", True, None),
    ],
)
async def test_qwen3guard(reply, strict, flagged):
    route = respx.post(f"{URL}/api/generate").mock(return_value=gen(reply))
    v = await Qwen3Guard(strict=strict, client=OllamaClient(URL)).classify("texto de prueba")
    assert v.flagged is flagged
    assert "USER: texto de prueba" in route.calls[0].request.content.decode()


@respx.mock
@pytest.mark.parametrize("reply,flagged", [("Yes", True), ("No", False), ("quizá", None)])
async def test_granite(reply, flagged):
    respx.post(f"{URL}/api/chat").mock(return_value=chat(reply))
    assert (await GraniteGuardian(client=OllamaClient(URL)).classify("x")).flagged is flagged


@respx.mock
async def test_safeguard_sends_policy_as_system():
    route = respx.post(f"{URL}/api/chat").mock(return_value=chat('{"flagged": true, "category": "hate"}'))
    v = await GptOssSafeguard(client=OllamaClient(URL)).classify("texto")
    assert v.flagged is True and v.category == "hate"
    body = route.calls[0].request.content.decode()
    assert '"role":"system"' in body.replace(" ", "") and "Texto:" not in body


def test_registry():
    for n in ("salguard", "qwen3guard", "qwen3guard-loose", "granite-guardian", "gpt-oss-safeguard"):
        assert build_system(n).name in (n, "qwen3guard-strict")
