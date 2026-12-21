"""Validate only the bounded synthetic registration result."""
import json
import re
import sys
from pathlib import Path

NAMES = {
    "Excel.Application", "Word.Application", "PowerPoint.Application",
    "MSProject.Application", "Visio.Application", "Outlook.Application",
    "AcroExch.App", "AcroExch.AVDoc", "AcroExch.PDDoc",
    "Scripting.FileSystemObject", "WScript.Shell", "Shell.Application",
}
GUID = re.compile(r"\{[0-9A-Fa-f]{8}-(?:[0-9A-Fa-f]{4}-){3}[0-9A-Fa-f]{12}\}")


def require(condition, message):
    # Evidence validation must not disappear under python -O.
    if not condition:
        raise ValueError(message)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "Duplicate JSON object key")
        result[key] = value
    return result


def validate(data):
    require(type(data) is dict and set(data) == {"schema", "processArch", "nativeArch", "records"},
            "Invalid result fields")
    require(type(data["schema"]) is int and data["schema"] == 1, "Invalid schema")
    require(type(data["processArch"]) is str and data["processArch"] in {"x86", "x64", "arm64", "unknown"},
            "Invalid process architecture")
    require(type(data["nativeArch"]) is str and data["nativeArch"] in {"x86", "x64", "arm64", "arm", "unknown"},
            "Invalid native architecture")
    require(type(data["records"]) is list, "Invalid records")
    seen = set()
    counts = {}
    for r in data["records"]:
        require(type(r) is dict and set(r) == {"progId", "view", "status", "clsid", "inproc", "local"},
                "Invalid registration fields")
        require(type(r["progId"]) is str and r["progId"] in NAMES, "Invalid program ID")
        require(type(r["view"]) is int and r["view"] in (32, 64), "Invalid registry view")
        key = (r["progId"], r["view"])
        require(key not in seen, "Duplicate registration")
        seen.add(key)
        status = r["status"]
        require(type(status) is str, "Invalid registration status")
        if status in {"server-key-present", "server-key-missing"}:
            require(type(r["clsid"]) is str and GUID.fullmatch(r["clsid"]), "Invalid class ID")
            require(type(r["inproc"]) is bool and type(r["local"]) is bool, "Invalid server flags")
            require((r["inproc"] or r["local"]) == (status == "server-key-present"),
                    "Contradictory registration status")
        else:
            require(status in {"not-found", "invalid-clsid", "unknown"}, "Invalid registration status")
            require(all(r[k] is None for k in ("clsid", "inproc", "local")),
                    "Unexpected registration data")
        counts[status] = counts.get(status, 0) + 1
    views = {32, 64} if data["nativeArch"] in {"x64", "arm64"} else {32}
    require(seen == {(n, v) for n in NAMES for v in views}, "Missing or unexpected registrations")
    return {"processArch": data["processArch"], "nativeArch": data["nativeArch"],
            "records": len(seen), "statuses": counts, "runtimeQualified": False}


def read_result(path):
    # Wine launchers may emit non-probe lines on stdout. Accept exactly one
    # complete probe record, and validate it before exposing any output.
    lines = Path(path).read_text().splitlines()
    candidates = [line for line in lines if line.startswith('{"schema":')]
    if len(candidates) != 1:
        raise ValueError(f"Expected one probe result, found {len(candidates)}")
    data = json.loads(candidates[0], object_pairs_hook=unique_object)
    summary = validate(data)
    return {"summary": summary, "registrations": data["records"]}


if __name__ == "__main__":
    print(json.dumps(read_result(sys.argv[1]), sort_keys=True))
