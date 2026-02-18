import re
import json
from typing import List, Dict
from agent import ollama_generate

def extract_claims(report_text: str) -> List[str]:
    prompt = f"""
Extract 8-12 factual claims from the report below.
Return as a numbered list. One sentence per claim.

REPORT:
{report_text}
"""
    out = ollama_generate(prompt)
    claims = []
    for line in out.splitlines():
        line = line.strip()
        m = re.match(r"^\d+[\).\-\:]\s*(.+)$", line)
        if m:
            claims.append(m.group(1).strip())
    return claims[:12]

def audit_claims(claims: List[str], evidence_text: str) -> List[Dict]:
    results = []
    for c in claims:
        prompt = f"""
Check whether the claim is supported by the evidence. Be strict.
Respond ONLY in JSON with keys:
supported (true/false), best_citation (chunk_X or null), rationale (short).

CLAIM:
{c}

EVIDENCE:
{evidence_text}
"""
        raw = ollama_generate(prompt)

        supported = None
        best_citation = None
        rationale = raw

        try:
            j = json.loads(raw)
            supported = bool(j.get("supported"))
            best_citation = j.get("best_citation")
            rationale = str(j.get("rationale", "")).strip()
        except Exception:
            pass

        results.append({
            "claim": c,
            "supported": supported,
            "best_citation": best_citation,
            "rationale": rationale
        })
    return results
