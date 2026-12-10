"""System registry: build a moderation system from a CLI name."""

from __future__ import annotations

from .base import System, SystemUnavailable, Verdict
from .ollama import LlamaGuard, LLMModerator, ShieldGemma
from .openai_mod import OpenAIModeration

# Local LLM-as-moderator aliases (models already installed in Ollama).
ALIASES = {"qwen": "qwen3.5:9b", "gptoss": "gpt-oss:20b", "lfm": "lfm2.5:8b"}
LOCAL_DEFAULT = "qwen,gptoss,lfm"
PENDING = ("openai", "llamaguard", "shieldgemma")  # adapters ready, need a key / authorised model download


def build_system(name: str) -> System:
    key = name.strip()
    if key == "openai":
        return OpenAIModeration()
    if key == "llamaguard":
        return LlamaGuard()
    if key == "shieldgemma":
        return ShieldGemma()
    if key in ALIASES:
        return LLMModerator(ALIASES[key])
    if key.startswith("ollama:"):
        return LLMModerator(key.removeprefix("ollama:"))
    raise ValueError(
        f"unknown system '{name}'. Use openai, llamaguard, shieldgemma, "
        f"{', '.join(ALIASES)} or ollama:<model>"
    )


__all__ = ["System", "SystemUnavailable", "Verdict", "build_system", "ALIASES", "PENDING", "LOCAL_DEFAULT"]
