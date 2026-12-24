"""CLI: python3 -m payproof.cli examples/sample-case.json [--demo]"""
from __future__ import annotations

import argparse
import json
import sys

from .core import InvoiceCase, autopsy_report, EVIDENCE_LABELS
from .nebius import persona_attacks, demo_persona_attacks, NebiusNotConfigured
from .tavily import verify_company


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="payproof", description="Autopsy an unpaid invoice before AP does.")
    ap.add_argument("case_file", help="JSON file describing the invoice case")
    ap.add_argument("--demo", action="store_true",
                    help="offline demo personas (no Nebius call); for trying the repo only")
    ap.add_argument("--out", help="write full JSON report to this path")
    args = ap.parse_args(argv)

    with open(args.case_file, encoding="utf-8") as fh:
        case = InvoiceCase(**json.load(fh))

    summary = (
        f"Vendor {case.vendor} invoiced {case.client} ${case.amount_usd:,.2f} "
        f"(invoice {case.invoice_id}, due {case.due_date}). "
        f"Evidence present: {[EVIDENCE_LABELS[k] for k in case.present()]}. "
        f"Evidence missing: {[EVIDENCE_LABELS[k] for k in case.missing()]}. "
        f"Notes: {case.notes or 'none'}"
    )
    if args.demo:
        attacks = demo_persona_attacks(case)
    else:
        try:
            attacks = persona_attacks(summary)
        except NebiusNotConfigured as e:
            print(f"error: {e}\nTip: re-run with --demo to try the repo offline.", file=sys.stderr)
            return 2

    report = autopsy_report(case, attacks)
    report["company_verification"] = verify_company(case.client)
    print(f"Payment Stall Risk: {report['payment_stall_risk']}/100 — {report['risk_band']}")
    for a in attacks:
        print(f"\n[{a['persona']}] ({a['source']})\n{a['attack']}")
    print("\nFix checklist:")
    for f in report["fix_checklist"]:
        print(f"  - {f['item']} (+{f['weight']}): {f['fix']}")
    print(f"\nProof packet head hash: {report['proof_packet']['head_hash']}")
    print("\nAP email draft:\n" + report["ap_email_draft"])
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2)
        print(f"\nFull report written to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
