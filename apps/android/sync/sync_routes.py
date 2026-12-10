"""Keep the native deep-link test cases in step with the site's first-party pages."""

import argparse
from pathlib import Path

ANDROID = Path(__file__).resolve().parents[1]
ROUTES = ANDROID.parent / "frontend/src/routes"
CASES = ANDROID / "app/src/test/resources/site-routes.txt"


def routes():
    paths = set()
    for file in ROUTES.rglob("*.tsx"):
        parts = list(file.relative_to(ROUTES).with_suffix("").parts)
        if any(part.startswith(("-", "_")) or ".test" in part for part in parts):
            continue
        if parts[-1] == "index":
            parts.pop()
        paths.add("/" + "/".join(parts))
    return "".join(path + "\n" for path in sorted(paths))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    opts = parser.parse_args()
    value = routes()
    if opts.check:
        if CASES.read_text("utf-8") != value:
            raise SystemExit(
                "Website routes changed. Update native navigation and regenerate site-routes.txt."
            )
    else:
        CASES.parent.mkdir(parents=True, exist_ok=True)
        CASES.write_text(value, encoding="utf-8", newline="\n")
