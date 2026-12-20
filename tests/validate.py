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


def validate(data):
    assert set(data) == {"schema", "processArch", "nativeArch", "records"}
    assert data["schema"] == 1
    assert data["processArch"] in {"x86", "x64", "arm64", "unknown"}
    assert data["nativeArch"] in {"x86", "x64", "arm64", "arm", "unknown"}
    seen = set()
    counts = {}
    for r in data["records"]:
        assert set(r) == {"progId", "view", "status", "clsid", "inproc", "local"}
        key = (r["progId"], r["view"])
        assert key not in seen and key[0] in NAMES and key[1] in (32, 64)
        seen.add(key)
        status = r["status"]
        if status in {"server-key-present", "server-key-missing"}:
            assert isinstance(r["clsid"], str) and GUID.fullmatch(r["clsid"])
            assert type(r["inproc"]) is bool and type(r["local"]) is bool
            assert (r["inproc"] or r["local"]) == (status == "server-key-present")
        else:
            assert status in {"not-found", "invalid-clsid", "unknown"}
            assert all(r[k] is None for k in ("clsid", "inproc", "local"))
        counts[status] = counts.get(status, 0) + 1
    views = {32, 64} if data["nativeArch"] in {"x64", "arm64"} else {32}
    assert seen == {(n, v) for n in NAMES for v in views}
    return {"processArch": data["processArch"], "nativeArch": data["nativeArch"],
            "records": len(seen), "statuses": counts, "runtimeQualified": False}


def read_result(path):
    # Wine launchers may emit non-probe lines on stdout. Accept exactly one
    # complete probe record, and validate it before exposing any output.
    lines = Path(path).read_text().splitlines()
    candidates = [line for line in lines if line.startswith('{"schema":1,')]
    if len(candidates) != 1:
        raise ValueError(f"Expected one probe result, found {len(candidates)}")
    data = json.loads(candidates[0])
    summary = validate(data)
    return {"summary": summary, "registrations": data["records"]}


if __name__ == "__main__":
    print(json.dumps(read_result(sys.argv[1]), sort_keys=True))
