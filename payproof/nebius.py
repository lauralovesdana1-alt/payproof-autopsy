"""Nebius Token Factory inference — called DIRECTLY, no router.

Official docs (accessed 2026-12-24):
- Base URL https://api.tokenfactory.nebius.com/v1/ (OpenAI-compatible)
  https://docs.tokenfactory.nebius.com/api-reference/introduction
- Example model in the official docs: meta-llama/Meta-Llama-3.1-70B-Instruct
  Override with NEBIUS_MODEL after checking the live catalog at
  https://tokenfactory.nebius.com/ (model availability changes).

The API key comes from the NEBIUS_API_KEY environment variable only.
It is never hardcoded, logged, or sent anywhere except Nebius.
"""
from __future__ import annotations

import json
import os
import urllib.request
import urllib.error

BASE_URL = os.environ.get("NEBIUS_BASE_URL", "https://api.tokenfactory.nebius.com/v1/")
DEFAULT_MODEL = os.environ.get("NEBIUS_MODEL", "meta-llama/Meta-Llama-3.1-70B-Instruct")

PERSONAS = [
    ("The Gatekeeper", "an AP clerk who rejects any packet missing a PO or portal invitation"),
    ("The Auditor", "an internal auditor hunting for unsigned scope and unverifiable delivery"),
    ("The Skeptic", "a finance manager who assumes the invoice is inflated until acceptance is proven"),
]


class NebiusNotConfigured(RuntimeError):
    pass


def chat(messages: list[dict], model: str | None = None, temperature: float = 0.4) -> str:
    key = os.environ.get("NEBIUS_API_KEY", "").strip()
    if not key:
        raise NebiusNotConfigured(
            "NEBIUS_API_KEY is not set. Get a key at https://tokenfactory.nebius.com/ "
            "(API keys -> Create API key) and export it; never commit it."
        )
    payload = json.dumps({
        "model": model or DEFAULT_MODEL,
        "messages": messages,
        "temperature": temperature,
    }).encode("utf-8")
    req = urllib.request.Request(
        BASE_URL.rstrip("/") + "/chat/completions",
        data=payload,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Nebius Token Factory HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:500]}") from e
    return data["choices"][0]["message"]["content"]


def persona_attacks(case_summary: str) -> list[dict]:
    """Each AP persona attacks the evidence packet via Token Factory."""
    attacks = []
    for name, role in PERSONAS:
        text = chat([
            {"role": "system", "content": (
                f"You are {name}: {role}. Attack this unpaid-invoice evidence packet. "
                "List the exact reasons you would stall payment, most fatal first, "
                "and the one document that would change your mind. Be specific and brief."
            )},
            {"role": "user", "content": case_summary},
        ])
        attacks.append({"persona": name, "attack": text.strip(), "source": "nebius-token-factory"})
    return attacks


def demo_persona_attacks(case) -> list[dict]:
    """Offline fallback so judges can run the repo without a key.

    Clearly labelled demo output — NOT model inference. Live runs need a
    real NEBIUS_API_KEY; inference calls Token Factory directly.
    """
    from .core import EVIDENCE_LABELS
    missing = [EVIDENCE_LABELS[k] for k in case.missing()]
    gap = "; ".join(missing) if missing else "no gaps found"
    return [
        {"persona": name, "source": "demo-offline",
         "attack": f"[DEMO — set NEBIUS_API_KEY for live Nebius inference] As {role}, "
                   f"I stall invoice {case.invoice_id}: missing {gap}."}
        for name, role in PERSONAS
    ]
