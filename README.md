# PayProof Autopsy

**Autopsy an unpaid invoice before AP does.**

Small vendors lose months to accounts-payable stalls they never saw coming:
a missing PO, an unsigned SOW, no named AP contact, acceptance never put in
writing. PayProof Autopsy attacks your own evidence packet first — three
adversarial AP-clerk personas (The Gatekeeper, The Auditor, The Skeptic),
powered by hosted LLM inference (Nebius Token Factory, called directly) — and returns:

- a **Payment Stall Risk score** (0–100) weighted by the evidence AP demands,
- the personas' exact reasons they would stall payment,
- a **fix checklist** ordered by impact (never backdate anything),
- a **SHA-256 hash-chained proof packet** (Scope → Delivery → Acceptance →
  Invoice) whose head hash breaks if any earlier entry is tampered with,
- a ready-to-send **AP follow-up email draft**.

The proof packet is an integrity proof only — not legal acceptance and not a
payment guarantee. The score is a pre-flight heuristic, not a credit rating.

## How Nebius is used

Hosted inference calls the **Nebius Token Factory API directly** (no
third-party router):

- Base URL: `https://api.tokenfactory.nebius.com/v1/` (OpenAI-compatible) —
  official docs: https://docs.tokenfactory.nebius.com/api-reference/introduction
- Default model: `meta-llama/Meta-Llama-3.1-70B-Instruct` (the model in the
  official docs example; override with `NEBIUS_MODEL` after checking the live
  catalog at https://tokenfactory.nebius.com/)
- Auth: `Authorization: Bearer $NEBIUS_API_KEY`, server-side only.

Optional: if `TAVILY_API_KEY` is set, the client company is checked for
public-web presence via Tavily before the autopsy. Without it, verification
is reported as skipped — never assumed.

## Setup

Python 3.10+, zero dependencies.

```bash
git clone <this-repo> && cd payproof-autopsy
cp .env.example .env   # then export the values, or:
export NEBIUS_API_KEY="your-token-factory-key"   # never commit this
```

Get a key at https://tokenfactory.nebius.com/ → API keys → Create API key.

## Run

```bash
# CLI (live Nebius inference)
python3 -m payproof.cli examples/sample-case.json --out report.json

# Offline demo (no key; clearly-labelled demo personas, NOT inference)
python3 -m payproof.cli examples/sample-case.json --demo

# Web UI / API
python3 -m payproof.server            # http://localhost:8080
curl -X POST localhost:8080/autopsy -H 'Content-Type: application/json' \
  -d @examples/sample-case.json
```

## Case format

See `examples/sample-case.json`. `evidence` flags: `signed_sow`,
`purchase_order`, `delivery_proof`, `written_acceptance`,
`original_invoice`, `ap_contact_named`. Sample data is fictional.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## License

MIT — see [LICENSE](LICENSE).

## Built by Dara Godmade

I build custom software and automation — mobile apps, web platforms, APIs —
that helps professional-services firms streamline operations, deliver better
for clients, and see measurable ROI in the first 90 days.

PayProof Autopsy grew out of real collections work: the invoice rarely
stalls on the amount — it stalls on missing evidence. If your firm's
workflow leaks hours the same way, start with a **$97 workflow teardown**:
one workflow mapped, leaks named, fixed-price fix plan.

- Website: https://dara-godmade.b12sites.com
- WhatsApp: +234 808 768 8071

Launched December 2026. No users or revenue claimed — this is a new,
open-source tool; issues and forks welcome.
