"""Build the native form contract from the website's FastAPI schema and explicit screen catalogue."""

import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUTPUT = HERE.parent / "app/src/main/assets/native-workspace.json"
OTHER_ROUTES = HERE / "other-api-routes.txt"
ALLOWED_ROLES = {"public", "member", "reviewer", "editor", "chief", "admin", "economy"}


def build(api):
    models = api["components"]["schemas"]

    def compact(schema, visited=()):
        if "$ref" in schema:
            name = schema["$ref"].rsplit("/", 1)[1]
            if name in visited:
                raise ValueError("Recursive input type " + name)
            return compact(models[name], (*visited, name))
        alternatives = [s for s in schema.get("anyOf", []) if s.get("type") != "null"]
        if alternatives:
            # Several legacy list fields accept a string or the canonical string array.
            schema = next(
                (s for s in alternatives if s.get("type") == "array"), alternatives[0]
            ) | {k: v for k, v in schema.items() if k not in {"anyOf", "title"}}
            return compact(schema, visited)
        result = {
            k: schema[k]
            for k in (
                "type",
                "format",
                "enum",
                "minimum",
                "maximum",
                "minLength",
                "maxLength",
                "minItems",
                "maxItems",
                "default",
            )
            if k in schema and schema[k] is not None
        }
        if schema.get("contentMediaType") == "application/octet-stream":
            result["format"] = "binary"
        if "const" in schema:
            result["enum"] = [schema["const"]]
        if "items" in schema:
            result["items"] = compact(schema["items"], visited)
        props = schema.get("properties")
        if props is not None:
            result["fields"] = [
                dict(
                    compact(s, visited), key=k, required=k in schema.get("required", [])
                )
                for k, s in props.items()
            ]
        elif schema.get("type") == "object":
            extra = schema.get("additionalProperties", True)
            if extra:
                result["values"] = (
                    compact(extra, visited)
                    if isinstance(extra, dict)
                    else {"type": "any"}
                )
        result.setdefault("type", "any")
        return result

    modules, seen = [], set()
    for raw in (HERE / "operations.txt").read_text("utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("["):
            key, title, role = line[1:-1].split("|")
            assert role in ALLOWED_ROLES
            module = dict(key=key, title=title, actions=[])
            modules.append(module)
            continue
        target, label, *optional = [v.strip() for v in line.split("|")]
        method, path = target.split(" ", 1)
        permission = optional[0] if optional else role
        assert permission in ALLOWED_ROLES and target not in seen, line
        seen.add(target)
        try:
            route = api["paths"]["/api/" + path][method.lower()]
        except KeyError:
            raise ValueError("Website contract no longer provides " + target) from None
        action = dict(method=method, path=path, title=label, role=permission)
        action["params"] = [
            dict(
                compact(p["schema"]),
                key=p["name"],
                where=p["in"],
                required=p.get("required", False),
            )
            for p in route.get("parameters", [])
            if p["in"] in {"path", "query"}
        ]
        for media, data in route.get("requestBody", {}).get("content", {}).items():
            if media not in {
                "application/json",
                "multipart/form-data",
                "application/x-www-form-urlencoded",
            }:
                raise ValueError((target, media))
            action.update(media=media, body=compact(data["schema"]))
            break
        module["actions"].append(action)
    return json.dumps(modules, ensure_ascii=False, separators=(",", ":")) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--schema",
        type=Path,
        help="Exported FastAPI OpenAPI JSON. Defaults to the local website backend.",
    )
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.schema:
        schema = json.loads(args.schema.read_text("utf-8"))
    else:
        import sys
        import os
        import secrets
        from cryptography.fernet import Fernet

        os.environ.setdefault("RUBBISH_SECRET_KEY", secrets.token_hex(32))
        os.environ.setdefault("RUBBISH_ADMIN_PASSWORD", secrets.token_urlsafe(30))
        os.environ.setdefault("RUBBISH_FERNET_KEY", Fernet.generate_key().decode())
        sys.path.insert(0, str(HERE.parents[1] / "backend"))
        from app.main import app

        schema = app.openapi()
    expected = build(schema)
    modules = json.loads(expected)
    form_routes = {
        f"{a['method']} /api/{a['path']}" for m in modules for a in m["actions"]
    }
    all_routes = {
        f"{method.upper()} {path}"
        for path, operations in schema["paths"].items()
        for method in operations
        if path.startswith("/api/")
        and method in {"get", "post", "put", "patch", "delete"}
    }
    remaining = sorted(all_routes - form_routes)
    inventory = (
        "# Website API outside the generated forms, including dedicated screens and server-only routes.\n"
        "# Review additions for Android when updating this snapshot.\n"
        + "".join(route + "\n" for route in remaining)
    )
    if args.check:
        if OUTPUT.read_text("utf-8") != expected:
            raise SystemExit(
                "The native Android contract differs from the website. Regenerate it with sync_contract.py."
            )
        if OTHER_ROUTES.read_text("utf-8") != inventory:
            raise SystemExit(
                "The website API surface changed. Review Android coverage, then regenerate with sync_contract.py."
            )
    else:
        OUTPUT.write_text(expected, encoding="utf-8", newline="\n")
        OTHER_ROUTES.write_text(inventory, encoding="utf-8", newline="\n")
    print(
        f"{len(modules)} native modules, {sum(len(m['actions']) for m in modules)} operations"
    )
