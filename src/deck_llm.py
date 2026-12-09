# -*- coding: utf-8 -*-
"""DeepSeek OpenAI-compatible JSON chat helper (stdlib only)."""
from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.request

from config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, DEEPSEEK_MODEL


def has_api_key() -> bool:
    key = (DEEPSEEK_API_KEY or "").strip()
    return bool(key) and "YOUR" not in key.upper()


def _endpoint() -> str:
    base = (DEEPSEEK_BASE_URL or "https://api.deepseek.com").rstrip("/")
    if base.endswith("/v1"):
        return base + "/chat/completions"
    return base + "/chat/completions"


def extract_json(text: str):
    """Extract the first JSON object/array from a model response."""
    if not text:
        return None
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.I)
    text = re.sub(r"\s*```$", "", text)
    start = text.find("{")
    end = text.rfind("}")
    if start < 0 or end <= start:
        return None
    candidate = text[start:end + 1]
    try:
        return json.loads(candidate)
    except Exception:
        return None


def _request(payload: dict, timeout: int = 120) -> dict:
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        _endpoint(),
        data=data,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer " + DEEPSEEK_API_KEY,
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def chat_json(system: str, user: str, temperature: float = 0.4,
              max_tokens: int = 3000, timeout: int = 120):
    """Return parsed JSON from a chat completion, or None on any failure."""
    if not has_api_key():
        return None
    payload = {
        "model": DEEPSEEK_MODEL,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "temperature": temperature,
        "max_tokens": max_tokens,
        "response_format": {"type": "json_object"},
    }
    try:
        data = _request(payload, timeout=timeout)
    except urllib.error.HTTPError as exc:
        body = ""
        try:
            body = exc.read().decode("utf-8", "replace")[:300]
        except Exception:
            pass
        print(f"[deck-llm] HTTP {exc.code}: {body}", file=sys.stderr)
        # Some OpenAI-compatible endpoints reject response_format; retry plain.
        payload.pop("response_format", None)
        try:
            data = _request(payload, timeout=timeout)
        except Exception as exc2:
            print(f"[deck-llm] retry failed: {exc2}", file=sys.stderr)
            return None
    except Exception as exc:
        print(f"[deck-llm] request failed: {exc}", file=sys.stderr)
        return None

    try:
        content = data["choices"][0]["message"]["content"]
    except Exception:
        print("[deck-llm] unexpected response shape", file=sys.stderr)
        return None
    parsed = extract_json(content)
    if parsed is None:
        preview = (content or "").encode("unicode_escape").decode("ascii")[:600]
        print(f"[deck-llm] could not parse JSON from response: {preview}", file=sys.stderr)
    return parsed
