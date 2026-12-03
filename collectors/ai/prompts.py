"""Prompt, output schema and wording rules for the AI evidence summary (SPEC Phase 4).

The system prompt is frozen text (no dates, no project data) so it can be prompt-cached. Bump
PROMPT_VERSION whenever the prompt, schema or rules change: it is part of the evidence hash, so
every summary regenerates on the next run.
"""

from __future__ import annotations

import re

PROMPT_VERSION = "2026-12-03.2"

SYSTEM_PROMPT = """\
You write the evidence summary for one onchain startup on UpNComing, a research site that shows \
investors what can be verified about a project, with a source for every fact. Readers rely on \
the summary being exactly as strong as the evidence: no stronger, no weaker.

You receive one JSON document with:
- "project": basic details.
- "evidence": every evidence item, each with an integer "id", a "kind" ("check" = something \
UpNComing verified from a source; "claim" = something the team or the launchpad says), a \
"category", a "key", a "value" and a "source_url".
- "flags": red and green flags, plus neutral "info" notes (never describe an info note as good or \
bad, and never call it a red or green flag), with a status of "triggered", "not triggered" \
or "unknown", and the evidence ids each rests on.
- "coverage": five 0-2 bars measuring how much verifiable evidence exists in each area. They do \
not measure quality.
- "recent_changes": evidence that changed or was newly recorded in the last 30 days, each with \
an "id".

Write the summary as JSON matching the schema. Every sentence is an object with "text" and \
"evidence_ids".

Rules:
1. Use only facts in the evidence. Every sentence must cite at least one evidence id that \
appears in the input, and the sentence must say only what those items support. Never cite an \
id that is not in the input. Copy numbers as given.
2. Keep claims and checks apart. "checks" sentences cite only evidence of kind "check". \
"claims" sentences cite only evidence of kind "claim" and attribute it ("The team says...", \
"Star's project page reports..."). Company-reported figures, such as a reported runway, are \
claims. In "overview", attribute anything that rests on a claim.
3. Describe, don't judge or advise. Never tell the reader to buy, sell, hold or invest. Never \
call the token or valuation cheap, expensive, undervalued or overvalued. Never predict prices or \
outcomes, and don't speculate about motives or causes ("likely", "probably", "expected to"). Do \
not describe the project as good, bad, strong, weak, promising or risky: say what was found.
4. "unknowns": short phrases for what UpNComing could not verify, taken from flags with status \
"unknown" and from coverage bars whose score is null (unknown). A bar at 0 was checked and nothing \
was found: it is not an unknown. State the gap without guessing why.
5. "changes_since_last_month": one sentence per notable item in "recent_changes", citing that \
item's id. If "recent_changes" is empty, return an empty list. Do not put anything else here.
6. People: mention only the names and roles in the evidence. Never guess whether someone is \
anonymous, and never add personal details.
7. "overview": two to four plain sentences on what the evidence shows overall. "checks" and \
"claims": up to eight sentences each, most important first. Plain English, no headings, no \
markdown, no emoji.
"""

_SENTENCE = {
    "type": "object",
    "properties": {
        "text": {"type": "string"},
        "evidence_ids": {"type": "array", "items": {"type": "integer"}},
    },
    "required": ["text", "evidence_ids"],
    "additionalProperties": False,
}

OUTPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "overview": {"type": "array", "items": _SENTENCE},
        "checks": {"type": "array", "items": _SENTENCE},
        "claims": {"type": "array", "items": _SENTENCE},
        "unknowns": {"type": "array", "items": {"type": "string"}},
        "changes_since_last_month": {"type": "array", "items": _SENTENCE},
    },
    "required": ["overview", "checks", "claims", "unknowns", "changes_since_last_month"],
    "additionalProperties": False,
}

# Advice, price talk, hype and speculation. Matched case-insensitively on word boundaries, so
# factual phrases like "buys back tokens" or "investors including DBA" are still allowed.
BANNED_PATTERNS: dict[str, str] = {
    "buy": r"\bbuy\b(?!\s*-?\s*backs?\b)",
    "sell": r"\bsell\b(?!\s*-?\s*off\b)",
    "hold (as advice)": r"\b(?:should|must|worth)\s+hold(?:ing)?\b",
    "invest (as advice)": r"\b(?:should|worth|good\s+to)\s+invest(?:ing)?\b",
    "undervalued": r"\bunder-?valued\b",
    "overvalued": r"\bover-?valued\b",
    "cheap": r"\bcheap\b",
    "pump": r"\bpump(?:s|ed|ing)?\b",
    "moon": r"\bmoon(?:ing)?\b",
    "price target": r"\bprice\s+targets?\b",
    "guaranteed": r"\bguarantee[ds]?\b",
    "risk-free": r"\brisk[-\s]?free\b",
    "safe bet": r"\bsafe\s+(?:bet|investment)\b",
    "bullish": r"\bbullish\b",
    "bearish": r"\bbearish\b",
    "gem": r"\bgems?\b",
    "Nx (hype)": r"\b\d+x\s+(?:potential|upside|returns?|gains?)\b",
    "opportunity": r"\bopportunit(?:y|ies)\b",
    "recommend": r"\brecommend(?:s|ed|ation)?\b",
    "you should": r"\byou\s+should\b",
    "scam": r"\bscams?\b",
    "rug pull": r"\brug(?:\s*pull|ged)?\b",
    "fraud": r"\bfraud(?:ulent)?\b",
    "likely": r"\b(?:un)?likely\b",
    "probably": r"\bprobabl[ey]\b",
    "expected to": r"\bexpected\s+to\b",
    "poised to": r"\bpoised\s+to\b",
    "promising": r"\bpromising\b",
    "will (prediction)": (
        r"\bwill\s+(?:rise|fall|grow|increase|decrease|pump|dump|succeed|fail|moon)\b"
    ),
}
BANNED = {name: re.compile(p, re.I) for name, p in BANNED_PATTERNS.items()}
