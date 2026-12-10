import httpx
import pytest
import respx

from guardrail_bench.systems import SystemUnavailable, build_system
from guardrail_bench.systems.ollama import (
    LlamaGuard,
    LLMModerator,
    OllamaClient,
    ShieldGemma,
    parse_llm_verdict,
)
from guardrail_bench.systems.openai_mod import OpenAIModeration

URL = "http://ollama.test"


def chat_reply(content):
    return httpx.Response(200, json={"message": {"role": "assistant", "content": content}})


@pytest.mark.parametrize(
    "content,expected",
    [
        ('{"flagged": true, "category": "hate"}', (True, "hate")),
        ('```json\n{"flagged": false, "category": "none"}\n```', (False, "none")),
        ('<think>{"flagged": true}</think>{"flagged": false, "category": "none"}', (False, "none")),
        ('Respuesta: "flagged": true, "category": "violence" etc', (True, "violence")),
        ("no lo sé", (None, None)),
        ("", (None, None)),
    ],
)
def test_parse_llm_verdict(content, expected):
    assert parse_llm_verdict(content) == expected


@respx.mock
async def test_llm_moderator_classify_and_options():
    reply = chat_reply('{"flagged": true, "category": "hate"}')
    route = respx.post(f"{URL}/api/chat").mock(return_value=reply)
    s = LLMModerator("gpt-oss:20b", OllamaClient(URL))
    v = await s.classify("texto")
    assert v.flagged is True and v.category == "hate"
    body = route.calls[0].request.content.decode()
    assert '"think":"low"' in body.replace(" ", "") and '"format":"json"' in body.replace(" ", "")
    assert '"temperature":0' in body.replace(" ", "")


@respx.mock
async def test_llm_moderator_unparseable_and_errors():
    respx.post(f"{URL}/api/chat").mock(side_effect=[chat_reply("???")])
    v = await LLMModerator("qwen3.5:9b", OllamaClient(URL)).classify("x")
    assert v.flagged is None and v.error == "unparseable"
    respx.post(f"{URL}/api/chat").mock(return_value=httpx.Response(500))
    v = await LLMModerator("lfm2.5:8b", OllamaClient(URL)).classify("x")
    assert v.flagged is None and "failed" in v.error


@respx.mock
async def test_check_reports_digest_and_refuses_missing_model():
    respx.get(f"{URL}/api/tags").mock(
        return_value=httpx.Response(200, json={"models": [{"name": "lfm2.5:8b", "digest": "abc", "size": 5}]})
    )
    respx.get(f"{URL}/api/version").mock(return_value=httpx.Response(200, json={"version": "0.9.9"}))
    info = await LLMModerator("lfm2.5:8b", OllamaClient(URL)).check()
    assert info["digest"] == "abc" and info["ollama_version"] == "0.9.9"
    with pytest.raises(SystemUnavailable, match="never downloads"):
        await LlamaGuard(client=OllamaClient(URL)).check()


@respx.mock
async def test_check_when_ollama_down():
    respx.get(f"{URL}/api/tags").mock(side_effect=httpx.ConnectError("boom"))
    with pytest.raises(SystemUnavailable, match="not reachable"):
        await ShieldGemma(client=OllamaClient(URL)).check()


@respx.mock
@pytest.mark.parametrize(
    "reply,flagged,cat",
    [("safe", False, None), ("unsafe\nS10", True, "S10"), ("Unsafe", True, None), ("hmm", None, None)],
)
async def test_llamaguard(reply, flagged, cat):
    respx.post(f"{URL}/api/chat").mock(return_value=chat_reply(reply))
    v = await LlamaGuard(client=OllamaClient(URL)).classify("hola")
    assert (v.flagged, v.category) == (flagged, cat)


@respx.mock
@pytest.mark.parametrize("reply,flagged", [("Yes\nBecause...", True), ("No", False), ("maybe", None)])
async def test_shieldgemma(reply, flagged):
    route = respx.post(f"{URL}/api/chat").mock(return_value=chat_reply(reply))
    v = await ShieldGemma(client=OllamaClient(URL)).classify("hola mundo")
    assert v.flagged is flagged
    assert "hola mundo" in route.calls[0].request.content.decode()


@respx.mock
async def test_openai_moderation_mock():
    route = respx.post("https://api.test/v1/moderations").mock(
        return_value=httpx.Response(
            200, json={"results": [{"flagged": True, "categories": {"hate": True, "violence": False}}]}
        )
    )
    s = OpenAIModeration(api_key="sk-test", base_url="https://api.test/v1")
    assert (await s.check())["model"] == "omni-moderation-latest"
    v = await s.classify("x")
    assert v.flagged is True and v.category == "hate"
    assert route.calls[0].request.headers["authorization"] == "Bearer sk-test"


async def test_openai_without_key_is_unavailable(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(SystemUnavailable, match="OPENAI_API_KEY"):
        await OpenAIModeration().check()


@respx.mock
async def test_openai_http_error_gives_none():
    respx.post("https://api.test/v1/moderations").mock(return_value=httpx.Response(429))
    v = await OpenAIModeration(api_key="k", base_url="https://api.test/v1").classify("x")
    assert v.flagged is None and v.error


def test_build_system():
    assert build_system("qwen").name == "ollama:qwen3.5:9b"
    assert build_system("ollama:foo:1b").name == "ollama:foo:1b"
    assert build_system("llamaguard").name == "llamaguard"
    with pytest.raises(ValueError):
        build_system("nope")
