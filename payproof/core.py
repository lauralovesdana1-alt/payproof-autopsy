"""Core logic: evidence scoring, hash-chained proof packet, AP draft.

No network here. Inference lives in nebius.py and is called directly
against the Nebius Token Factory API (never through a router).
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone

# Evidence items an AP clerk typically demands before releasing payment.
EVIDENCE_WEIGHTS = {
    "signed_sow": 25,
    "purchase_order": 20,
    "delivery_proof": 20,
    "written_acceptance": 20,
    "original_invoice": 10,
    "ap_contact_named": 5,
}

EVIDENCE_LABELS = {
    "signed_sow": "Signed SOW / contract",
    "purchase_order": "Customer purchase order (PO)",
    "delivery_proof": "Delivery proof (timestamps, artifacts, logs)",
    "written_acceptance": "Written client acceptance",
    "original_invoice": "Original invoice as first sent",
    "ap_contact_named": "Named AP contact / portal invitation",
}


@dataclass
class InvoiceCase:
    vendor: str
    client: str
    invoice_id: str
    amount_usd: float
    due_date: str
    contact_name: str = ""
    evidence: dict = field(default_factory=dict)  # key -> bool
    notes: str = ""

    def present(self) -> list[str]:
        return [k for k in EVIDENCE_WEIGHTS if self.evidence.get(k)]

    def missing(self) -> list[str]:
        return [k for k in EVIDENCE_WEIGHTS if not self.evidence.get(k)]


def stall_risk_score(case: InvoiceCase) -> int:
    """0 = ready to pay, 100 = will stall. Missing evidence drives risk."""
    earned = sum(EVIDENCE_WEIGHTS[k] for k in case.present())
    return 100 - earned


def risk_band(score: int) -> str:
    if score <= 15:
        return "LOW — packet is payment-ready"
    if score <= 40:
        return "MEDIUM — one or two gaps AP will query"
    if score <= 70:
        return "HIGH — AP will stall this"
    return "CRITICAL — AP cannot pay this as-is"


def fix_checklist(case: InvoiceCase) -> list[dict]:
    fixes = {
        "signed_sow": "Attach the signed SOW/contract, or get a countersigned scope confirmation. Never backdate.",
        "purchase_order": "Ask the buyer to issue/confirm the PO number in writing.",
        "delivery_proof": "Bundle delivery timestamps, artifact links and logs into the proof packet.",
        "written_acceptance": "Ask the client contact to confirm acceptance in writing (one sentence is enough).",
        "original_invoice": "Attach the original invoice exactly as first sent, not a re-issued copy.",
        "ap_contact_named": "Ask the buyer to name the AP contact or send the portal (Payee Central / Ariba) invitation.",
    }
    return [
        {"item": EVIDENCE_LABELS[k], "weight": EVIDENCE_WEIGHTS[k], "fix": fixes[k]}
        for k in sorted(case.missing(), key=lambda k: -EVIDENCE_WEIGHTS[k])
    ]


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def proof_packet(case: InvoiceCase) -> dict:
    """SHA-256 hash-chained packet: Scope -> Delivery -> Acceptance -> Invoice.

    Each link hashes the previous link, so tampering with any earlier
    entry breaks every later hash. Integrity proof only — it is not
    legal acceptance and does not by itself compel payment.
    """
    stages = [
        ("scope", {"signed_sow": bool(case.evidence.get("signed_sow")),
                   "purchase_order": bool(case.evidence.get("purchase_order"))}),
        ("delivery", {"delivery_proof": bool(case.evidence.get("delivery_proof"))}),
        ("acceptance", {"written_acceptance": bool(case.evidence.get("written_acceptance"))}),
        ("invoice", {"invoice_id": case.invoice_id, "amount_usd": case.amount_usd,
                     "due_date": case.due_date,
                     "original_invoice": bool(case.evidence.get("original_invoice"))}),
    ]
    chain, prev = [], "GENESIS"
    for name, payload in stages:
        body = json.dumps({"stage": name, "payload": payload, "prev": prev},
                          sort_keys=True, separators=(",", ":"))
        digest = _sha256(body)
        chain.append({"stage": name, "payload": payload, "prev_hash": prev, "hash": digest})
        prev = digest
    return {
        "vendor": case.vendor, "client": case.client, "invoice_id": case.invoice_id,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "chain": chain, "head_hash": prev,
        "note": "Integrity proof only; not legal acceptance or a payment guarantee.",
    }


def verify_packet(packet: dict) -> bool:
    prev = "GENESIS"
    for link in packet.get("chain", []):
        body = json.dumps({"stage": link["stage"], "payload": link["payload"], "prev": prev},
                          sort_keys=True, separators=(",", ":"))
        if _sha256(body) != link["hash"] or link["prev_hash"] != prev:
            return False
        prev = link["hash"]
    return prev == packet.get("head_hash")


def ap_email_draft(case: InvoiceCase) -> str:
    missing = ", ".join(EVIDENCE_LABELS[k] for k in case.missing()) or "nothing — packet complete"
    greeting = f"Hi {case.contact_name}," if case.contact_name else "Hello,"
    return f"""{greeting}

Following up on invoice {case.invoice_id} for ${case.amount_usd:,.2f}, due {case.due_date}.

Before AP reviews it, I want to make sure the packet is complete. Items I still need from your side: {missing}.

Could you confirm the AP contact / portal route for this invoice, and the expected payment date once the packet is complete?

Thank you,
{case.vendor}"""


def autopsy_report(case: InvoiceCase, persona_attacks: list[dict]) -> dict:
    score = stall_risk_score(case)
    return {
        "case": asdict(case),
        "payment_stall_risk": score,
        "risk_band": risk_band(score),
        "present_evidence": [EVIDENCE_LABELS[k] for k in case.present()],
        "missing_evidence": [EVIDENCE_LABELS[k] for k in case.missing()],
        "persona_attacks": persona_attacks,
        "fix_checklist": fix_checklist(case),
        "proof_packet": proof_packet(case),
        "ap_email_draft": ap_email_draft(case),
    }
