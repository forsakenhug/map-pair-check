"""Offline evidence for an explicit JavaScript / external source map pair."""
import argparse
import json
import re
from pathlib import Path

UUID = r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}"
MARKER = re.compile(r"^[ \t]*//[#@][ \t]*debugId[ \t]*=[ \t]*(\S*)[ \t]*\r?$", re.M)
LIMIT = 32 * 1024 * 1024


def read(path):
    with path.open("rb") as stream:
        blob = stream.read(LIMIT + 1)
    if len(blob) > LIMIT:
        raise ValueError(f"{path.name}: exceeds 32 MiB")
    return blob.decode("utf-8-sig")


def debug_id(value):
    if not isinstance(value, str) or not re.fullmatch(UUID, value, re.I):
        raise ValueError("invalid Debug ID; expected a UUID")
    return value.lower()


def compare(js, source_map, expected):
    ids = {debug_id(value) for value in MARKER.findall(read(js))}
    if len(ids) > 1:
        raise ValueError("bundle contains conflicting Debug ID comments")
    bundle_id = next(iter(ids), None)
    document = json.loads(read(source_map))
    if (not isinstance(document, dict) or document.get("version") != 3
            or "sections" in document or not isinstance(document.get("mappings"), str)):
        raise ValueError("expected a flat v3 source map")
    map_ids = {debug_id(document[key]) for key in ("debug_id", "debugId") if key in document}
    if len(map_ids) > 1:
        raise ValueError("source map contains conflicting Debug ID fields")
    map_id = next(iter(map_ids), None)
    sources = document.get("sources")
    contents = document.get("sourcesContent")
    if not isinstance(sources, list) or any(not isinstance(name, str) for name in sources):
        raise ValueError("expected a sources array of strings")
    if contents is not None and (not isinstance(contents, list) or len(contents) != len(sources)
            or any(item is not None and not isinstance(item, str) for item in contents)):
        raise ValueError("sourcesContent must be absent or align with sources")
    no_content = len(sources) if contents is None else contents.count(None)
    if bundle_id is None or map_id is None:
        status = "missing_debug_id"
    elif bundle_id != map_id:
        status = "pair_mismatch"
    elif expected is not None and bundle_id != expected:
        status = "event_mismatch"
    else:
        status = "match"
    return {"status": status, "bundleDebugId": bundle_id, "mapDebugId": map_id,
            "expectedDebugId": expected, "sourcesWithoutEmbeddedText": no_content,
            "sourceCount": len(sources)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("source_map", type=Path)
    parser.add_argument("--expected-debug-id", help="Debug ID reported by the event, if known")
    args = parser.parse_args()
    try:
        expected = debug_id(args.expected_debug_id) if args.expected_debug_id is not None else None
        report = compare(args.bundle, args.source_map, expected)
    except (OSError, ValueError, RecursionError) as exc:
        parser.exit(2, f"input error: {exc}\n")
    print(json.dumps(report, indent=2))
    return 0 if report["status"] == "match" else 1


if __name__ == "__main__":
    raise SystemExit(main())
