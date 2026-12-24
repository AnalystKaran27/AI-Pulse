"""Writes site/rules.js, so the app in the browser judges a headline by exactly the same word rules as the collector.

    python collector/share.py
"""
import json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import collect, reader, rules


def text():
    r = lambda p: [p.pattern, "i" if p.flags & re.I else ""]
    data = {"about": r(rules.ABOUT_AI), "not": r(rules.NOT_NEWS), "strong": r(rules.STRONG), "hollow": r(reader.HOLLOW), "stop": sorted(collect._STOP), "why": list(reader.WHY),
            "topics": {t: [[w, p.pattern] for w, p in rows] for t, rows in rules._RULES.items()}}
    return "// Made by collector/share.py from the collector's rules. Do not edit by hand.\nwindow.RULES=" + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n"


OUT = Path(__file__).parent.parent / "site" / "rules.js"
if __name__ == "__main__":
    OUT.write_text(text(), "utf-8")
