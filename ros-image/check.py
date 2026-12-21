"""Compare exact guest receipts against Windows run 50709898415."""
import json
import os
from pathlib import Path


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate receipt key: " + key)
        result[key] = value
    return result


def same_json(a, b):
    return json.dumps(a, sort_keys=True, allow_nan=False) == json.dumps(b, sort_keys=True, allow_nan=False)


def verify(data):
    if not data.endswith(b"\n"):
        return None
    rows = [json.loads(line, object_pairs_hook=unique_object) for line in data.splitlines() if line.strip()]
    if not rows or rows[-1].get("case") != "done":
        return None
    for row in rows:
        print("SYSTEM_RECEIPT="+json.dumps(row), flush=True)
    ref = json.loads(Path(__file__).with_name("windows.json").read_text())
    mode = os.environ["IMAGE"]
    if mode not in ("stock", "base", "trial"):
        raise ValueError(mode)
    if mode != "trial":
        for row in ref[3:7]:
            row["typeCompPresent"] = True
        ref[9]["extra"] = 1
    if not same_json(rows, ref):
        raise ValueError("unexpected rows: "+str([i for i in range(max(len(rows), len(ref)))
                          if not same_json(rows[i:i+1], ref[i:i+1])]))
    return 0
