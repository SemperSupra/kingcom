"""Validate the public five-case fixture before and after the experiment."""
import json
from pathlib import Path
import sys

NAMES = ["GUID", "OLE_TRISTATE", "IDispatch", "OLE_COLOR", "NoSuchKingComType"]

def read(path):
    rows = [json.loads(line) for line in Path(path).read_text(errors="replace").splitlines()
            if line.startswith('{"schema":1,"scenario":"stdole2-kinds"')]
    if [row["name"] for row in rows] != NAMES:
        raise ValueError("Missing or repeated fixture cases")
    for row in rows:
        if set(row) != {"schema", "scenario", "name", "bind", "describe",
                        "typeInfoPresent", "typeCompPresent", "kind"}:
            raise ValueError("Unexpected receipt fields")
    return rows

before, after = map(read, sys.argv[1:])
for a, b in zip(before, after):
    if a["bind"] != "0x00000000" or b["bind"] != "0x00000000":
        raise SystemExit("Bind failed")
    if a["name"] == NAMES[-1]:
        if a != b or a["typeInfoPresent"] or a["typeCompPresent"]:
            raise SystemExit("Missing-name behavior changed")
    else:
        if not a["typeInfoPresent"] or not a["typeCompPresent"]:
            raise SystemExit("Unexpected baseline")
        if not b["typeInfoPresent"] or b["typeCompPresent"]:
            raise SystemExit("Unexpected candidate output")
        if any(a[k] != b[k] for k in ("describe", "kind")):
            raise SystemExit("Type description changed")
print(json.dumps({"status": "scenario-match", "cases": len(after)}))
