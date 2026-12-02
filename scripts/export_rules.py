"""Write web/lib/rules.ts (flag titles) from collectors/flags/rules.py.

Run: python scripts/export_rules.py
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from collectors.flags.rules import RULES  # noqa: E402

rules = {r.id: {"title": r.title, "color": r.color} for r in RULES}
out = "/** Generated from collectors/flags/rules.py by `python scripts/export_rules.py`. "
out += "Do not edit. */\n"
out += 'export const RULES: Record<string, { title: string; color: "red" | "green" }> = '
out += json.dumps(rules, indent=2) + ";\n"
out += "export const RULE_ORDER: string[] = " + json.dumps([r.id for r in RULES]) + ";\n"
(ROOT / "web" / "lib" / "rules.ts").write_text(out)
print(f"wrote {len(rules)} rules")
