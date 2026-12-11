"""Copy first-party writing guidance into an offline Android asset."""

import argparse
import ast
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
GUIDES = ROOT / "apps/frontend/src/components/guide"
TARGET = ROOT / "apps/android/app/src/main/assets/journal-guides.json"
STRING = r"'(?:\\.|[^'\\])*'"


def strings(text):
    return [ast.literal_eval(s) for s in re.findall(STRING, text)]


def sections(filename, lang):
    source = (
        (GUIDES / filename).read_text(encoding="utf-8").split("export function", 1)[0]
    )
    output = []
    for match in re.finditer(
        r"\b" + lang + r":\s*(?:\{(.*?)\}|\[(.*?)\])", source, re.S
    ):
        value = strings(match.group(1) or match.group(2))
        if len(value) < 2:
            raise ValueError("Invalid guide section: " + filename)
        output.append(value)
    if not output:
        raise ValueError("No guide sections: " + filename)
    return output


def render():
    pages = {
        "policies": "community-rules.tsx",
        "authors": "research-guide.tsx",
        "help": "community-guide.tsx",
    }
    data = {
        key: {lang: sections(file, lang) for lang in ("zh", "en")}
        for key, file in pages.items()
    }
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    content = render()
    if args.check:
        if TARGET.read_text(encoding="utf-8") != content:
            raise SystemExit("Update native journal guides with sync/sync_guides.py.")
    else:
        TARGET.write_text(content, encoding="utf-8", newline="\n")
