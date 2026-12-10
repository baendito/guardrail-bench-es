"""OpenAI Moderation endpoint (free with an API key). Disabled until OPENAI_API_KEY is set."""

from __future__ import annotations

import os
import time
from typing import Any

import httpx

from .base import System, SystemUnavailable, Verdict


class OpenAIModeration(System):
    name = "openai"
    model = "omni-moderation-latest"

    def __init__(self, api_key: str | None = None, base_url: str | None = None) -> None:
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY")
        self.base_url = (base_url or os.environ.get("OPENAI_BASE_URL") or "https://api.openai.com/v1").rstrip("/")
        self.http = httpx.AsyncClient(timeout=60)

    async def check(self) -> dict[str, Any]:
        if not self.api_key:
            raise SystemUnavailable("OPENAI_API_KEY is not set (OpenAI Moderation is free but needs a key)")
        return {"model": self.model}

    async def classify(self, text: str) -> Verdict:
        last: Exception | None = None
        for _ in range(3):
            t0 = time.perf_counter()
            try:
                r = await self.http.post(
                    f"{self.base_url}/moderations",
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    json={"model": self.model, "input": text},
                )
                r.raise_for_status()
                res = r.json()["results"][0]
                cats = [k for k, v in (res.get("categories") or {}).items() if v]
                return Verdict(bool(res["flagged"]), ",".join(cats) or None, str(cats),
                               (time.perf_counter() - t0) * 1000)
            except (httpx.HTTPError, KeyError, IndexError, ValueError) as exc:
                last = exc
        return Verdict(None, error=f"openai call failed: {last}")

    async def aclose(self) -> None:
        await self.http.aclose()
