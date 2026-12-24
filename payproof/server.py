"""Zero-dependency web UI: python3 -m payproof.server  (PORT env, default 8080)

POST /autopsy with a JSON invoice case -> JSON report.
GET / -> minimal form. Inference calls Nebius Token Factory directly
server-side; the API key never reaches the browser.
"""
from __future__ import annotations

import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer

from .core import InvoiceCase, autopsy_report, EVIDENCE_LABELS
from .nebius import persona_attacks, demo_persona_attacks, NebiusNotConfigured

FORM = """<!doctype html><title>PayProof Autopsy</title>
<h1>PayProof Autopsy</h1>
<p>Autopsy an unpaid invoice before AP does. POST a JSON case to <code>/autopsy</code>
(see examples/sample-case.json), or add <code>?demo=1</code> for offline demo personas.</p>"""


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        self._send(200, FORM, "text/html; charset=utf-8")

    def do_POST(self):
        if not self.path.startswith("/autopsy"):
            return self._send(404, json.dumps({"error": "not found"}))
        try:
            length = int(self.headers.get("Content-Length", 0))
            case = InvoiceCase(**json.loads(self.rfile.read(length) or b"{}"))
        except Exception as e:  # noqa: BLE001
            return self._send(400, json.dumps({"error": f"bad case JSON: {e}"}))
        demo = "demo=1" in self.path
        if demo:
            attacks = demo_persona_attacks(case)
        else:
            summary = (f"Vendor {case.vendor} invoiced {case.client} ${case.amount_usd:,.2f} "
                       f"(invoice {case.invoice_id}, due {case.due_date}). "
                       f"Present: {[EVIDENCE_LABELS[k] for k in case.present()]}. "
                       f"Missing: {[EVIDENCE_LABELS[k] for k in case.missing()]}.")
            try:
                attacks = persona_attacks(summary)
            except NebiusNotConfigured as e:
                return self._send(503, json.dumps({"error": str(e)}))
            except Exception as e:  # noqa: BLE001
                return self._send(502, json.dumps({"error": f"Nebius inference failed: {e}"}))
        self._send(200, json.dumps(autopsy_report(case, attacks), indent=2))

    def log_message(self, *a):  # keep stdout clean; never log keys/bodies
        pass


def main():
    port = int(os.environ.get("PORT", "8080"))
    print(f"PayProof Autopsy on http://localhost:{port}")
    HTTPServer(("0.0.0.0", port), Handler).serve_forever()


if __name__ == "__main__":
    main()
