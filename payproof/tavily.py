"""Optional Tavily verification hook (Builder Program partner).

If TAVILY_API_KEY is set, verify the client company exists publicly
before the autopsy. Absent a key, this is a no-op — never fabricated.
"""
from __future__ import annotations

import json
import os
import urllib.request


def verify_company(company: str) -> dict:
    key = os.environ.get("TAVILY_API_KEY", "").strip()
    if not key:
        return {"company": company, "verified": None,
                "note": "TAVILY_API_KEY not set; verification skipped, not assumed."}
    payload = json.dumps({"api_key": key, "query": f"{company} company official site",
                          "max_results": 3}).encode("utf-8")
    req = urllib.request.Request("https://api.tavily.com/search", data=payload,
                                 headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    results = [{"title": r.get("title"), "url": r.get("url")} for r in data.get("results", [])]
    return {"company": company, "verified": bool(results), "results": results,
            "note": "Public-web presence only; not proof of a contract or debt."}
